"""
Telegram Channel

Telegram messaging integration using python-telegram-bot.
"""

import asyncio
from typing import AsyncIterator, Optional
import logging

from .base import Channel, ChannelConfig, ChannelStatus
from ..messaging.message import Message, SenderType

logger = logging.getLogger(__name__)


class TelegramChannel(Channel):
    """Telegram messaging channel."""

    def __init__(self, config: ChannelConfig):
        """Initialize Telegram channel.

        Args:
            config: Channel configuration (must include token and chat_id)
        """
        super().__init__(config)

        self._token = self.config.config.get("token")
        self._chat_id = self.config.config.get("chat_id")

        if not self._token or not self._chat_id:
            raise ValueError("Telegram channel requires 'token' and 'chat_id' in config")

        self._application: Optional[Any] = None
        self._bot: Optional[Any] = None
        self._message_queue: asyncio.Queue[Message] = asyncio.Queue()

    async def connect(self) -> None:
        """Connect to Telegram."""
        try:
            from telegram import Update
            from telegram.ext import Application, CommandHandler, MessageHandler, filters
        except ImportError:
            raise ImportError("python-telegram-bot is required for Telegram channel")

        self._status = ChannelStatus.CONNECTING

        # Build application
        self._application = Application.builder().token(self._token).build()
        self._bot = self._application.bot

        # Register message handler
        async def handle_message(update: Update, context):
            if update.message and update.message.text:
                msg = Message(
                    content=update.message.text,
                    channel="telegram",
                    sender=SenderType.USER.value,
                    metadata={
                        "user_id": str(update.effective_user.id),
                        "username": update.effective_user.username,
                        "message_id": str(update.message.message_id),
                    },
                )
                await self._message_queue.put(msg)

        self._application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
        )

        # Start application
        await self._application.initialize()
        await self._application.start()

        # Run in background
        asyncio.create_task(self._application.updater.start_polling())

        self._status = ChannelStatus.CONNECTED
        logger.info("Connected to Telegram")

    async def disconnect(self) -> None:
        """Disconnect from Telegram."""
        if self._application:
            await self._application.updater.stop()
            await self._application.stop()
            await self._application.shutdown()
        self._status = ChannelStatus.DISCONNECTED

    async def send(self, message: Message) -> bool:
        """Send a message to Telegram.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        if not self._bot or self._status != ChannelStatus.CONNECTED:
            return False

        try:
            await self._bot.send_message(
                chat_id=self._chat_id,
                text=message.content,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send to Telegram: {e}")
            return False

    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from Telegram.

        Yields:
            Messages from Telegram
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
