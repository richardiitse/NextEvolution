"""
Terminal Channel

Default terminal/console messaging channel.
"""

import asyncio
from typing import AsyncIterator
import logging

from .base import Channel, ChannelConfig, ChannelStatus
from ..messaging.message import Message, SenderType

logger = logging.getLogger(__name__)


class TerminalChannel(Channel):
    """Terminal/console messaging channel."""

    def __init__(self, config: ChannelConfig):
        """Initialize terminal channel.

        Args:
            config: Channel configuration
        """
        super().__init__(config)
        self._message_queue: asyncio.Queue[Message] = asyncio.Queue()

    async def connect(self) -> None:
        """Connect to terminal (always available)."""
        self._status = ChannelStatus.CONNECTED
        logger.info("Terminal channel connected")

    async def disconnect(self) -> None:
        """Disconnect from terminal."""
        self._status = ChannelStatus.DISCONNECTED
        logger.info("Terminal channel disconnected")

    async def send(self, message: Message) -> bool:
        """Send a message to terminal.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        try:
            # Format output
            sender_str = message.sender.upper()
            content = message.content

            # Color code based on sender
            if message.sender == SenderType.AGENT.value:
                print(f"\033[32m[{sender_str}]\033[0m {content}")
            elif message.sender == SenderType.SYSTEM.value:
                print(f"\033[33m[{sender_str}]\033[0m {content}")
            elif message.sender == SenderType.USER.value:
                print(f"\033[36m[{sender_str}]\033[0m {content}")
            else:
                print(f"[{sender_str}] {content}")

            return True
        except Exception as e:
            logger.error(f"Failed to send to terminal: {e}")
            return False

    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from terminal input.

        Yields:
            Messages from user input
        """
        while self._running:
            try:
                message = await asyncio.wait_for(
                    self._message_queue.get(),
                    timeout=0.5
                )
                yield message
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    async def submit_input(self, content: str) -> None:
        """Submit user input as a message.

        Args:
            content: User input content
        """
        message = Message(
            content=content,
            channel="terminal",
            sender=SenderType.USER.value,
        )
        await self._message_queue.put(message)
