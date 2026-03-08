"""
Message Manager

Central message handling system with routing, history, and channel integration.
"""

import asyncio
from collections import deque
from datetime import datetime
from typing import AsyncIterator, Callable, Dict, List, Optional, Set
from pathlib import Path
import json
import logging

from .message import Message, ChannelType
from .handlers.base import BaseHandler

logger = logging.getLogger(__name__)


class MessageManager:
    """Central message management system."""

    def __init__(
        self,
        history_file: Optional[Path] = None,
        max_history: int = 1000,
    ):
        """Initialize message manager.

        Args:
            history_file: Path to store message history
            max_history: Maximum number of messages to keep in memory
        """
        self.history_file = history_file or Path(".omc/messaging/history.jsonl")
        self.max_history = max_history

        # Message storage
        self._history: deque[Message] = deque(maxlen=max_history)
        self._pending: deque[Message] = deque()

        # Channel handlers
        self._handlers: Dict[str, BaseHandler] = {}
        self._active_channels: Set[str] = set()

        # Event callbacks
        self._on_message_callbacks: List[Callable[[Message], None]] = []

        # Message queue for async processing
        self._message_queue: asyncio.Queue[Message] = asyncio.Queue()
        self._running = False

    async def start(self) -> None:
        """Start the message manager."""
        if self._running:
            return

        self._running = True

        # Load history
        await self._load_history()

        # Start processing loop
        asyncio.create_task(self._process_messages())

        logger.info("MessageManager started")

    async def stop(self) -> None:
        """Stop the message manager."""
        self._running = False

        # Persist history
        await self._persist_history()

        # Stop all handlers
        for handler in self._handlers.values():
            await handler.stop()

        logger.info("MessageManager stopped")

    def register_handler(self, channel: str, handler: BaseHandler) -> None:
        """Register a channel handler.

        Args:
            channel: Channel name
            handler: Handler instance
        """
        self._handlers[channel] = handler
        logger.info(f"Registered handler for channel: {channel}")

    async def activate_channel(self, channel: str) -> bool:
        """Activate a messaging channel.

        Args:
            channel: Channel name

        Returns:
            True if activation successful
        """
        if channel not in self._handlers:
            logger.warning(f"No handler registered for channel: {channel}")
            return False

        if channel in self._active_channels:
            return True

        handler = self._handlers[channel]
        try:
            await handler.start()
            self._active_channels.add(channel)
            logger.info(f"Activated channel: {channel}")
            return True
        except Exception as e:
            logger.error(f"Failed to activate channel {channel}: {e}")
            return False

    async def deactivate_channel(self, channel: str) -> None:
        """Deactivate a messaging channel.

        Args:
            channel: Channel name
        """
        if channel not in self._active_channels:
            return

        self._active_channels.discard(channel)

        if channel in self._handlers:
            await self._handlers[channel].stop()

        logger.info(f"Deactivated channel: {channel}")

    async def send(self, message: Message) -> bool:
        """Send a message through the appropriate channel.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        # Add to history
        self._history.append(message)

        # Route to channel handler
        channel = message.channel
        if channel in self._handlers and channel in self._active_channels:
            try:
                await self._handlers[channel].send(message)
                await self._notify_callbacks(message)
                return True
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                return False
        else:
            # No handler - queue for processing
            await self._message_queue.put(message)
            return True

    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from all active channels.

        Yields:
            Messages from active channels
        """
        while self._running:
            # Collect messages from all active handlers
            for channel in self._active_channels:
                handler = self._handlers[channel]
                try:
                    async for message in handler.receive():
                        self._history.append(message)
                        await self._notify_callbacks(message)
                        yield message
                except Exception as e:
                    logger.error(f"Error receiving from {channel}: {e}")

            # Also process queued messages
            try:
                message = await asyncio.wait_for(
                    self._message_queue.get(),
                    timeout=0.1
                )
                yield message
            except asyncio.TimeoutError:
                continue

    def on_message(self, callback: Callable[[Message], None]) -> None:
        """Register a callback for incoming messages.

        Args:
            callback: Function to call with each message
        """
        self._on_message_callbacks.append(callback)

    async def get_history(
        self,
        channel: Optional[str] = None,
        limit: int = 100,
    ) -> List[Message]:
        """Get message history.

        Args:
            channel: Filter by channel (None for all)
            limit: Maximum number of messages to return

        Returns:
            List of messages
        """
        messages = list(self._history)

        if channel:
            messages = [m for m in messages if m.channel == channel]

        return messages[-limit:]

    async def _process_messages(self) -> None:
        """Background message processing loop."""
        while self._running:
            try:
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break

    async def _notify_callbacks(self, message: Message) -> None:
        """Notify all registered callbacks."""
        for callback in self._on_message_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(message)
                else:
                    callback(message)
            except Exception as e:
                logger.error(f"Error in message callback: {e}")

    async def _load_history(self) -> None:
        """Load message history from disk."""
        if not self.history_file.exists():
            return

        try:
            with open(self.history_file, "r") as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        message = Message.from_dict(data)
                        self._history.append(message)

            logger.info(f"Loaded {len(self._history)} messages from history")
        except Exception as e:
            logger.error(f"Failed to load history: {e}")

    async def _persist_history(self) -> None:
        """Persist message history to disk."""
        if not self.history_file.parent.exists():
            self.history_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(self.history_file, "w") as f:
                for message in self._history:
                    json.dump(message.to_dict(), f)
                    f.write("\n")

            logger.info(f"Persisted {len(self._history)} messages to history")
        except Exception as e:
            logger.error(f"Failed to persist history: {e}")
