"""
Discord Channel

Discord messaging integration using discord.py.
"""

import asyncio
from typing import AsyncIterator, Optional
import logging

from .base import Channel, ChannelConfig, ChannelStatus
from ..messaging.message import Message, SenderType

logger = logging.getLogger(__name__)


class DiscordChannel(Channel):
    """Discord messaging channel."""

    def __init__(self, config: ChannelConfig):
        """Initialize Discord channel.

        Args:
            config: Channel configuration (must include token and channel_id)
        """
        super().__init__(config)

        self._token = self.config.config.get("token")
        self._channel_id = self.config.config.get("channel_id")

        if not self._token or not self._channel_id:
            raise ValueError("Discord channel requires 'token' and 'channel_id' in config")

        self._client: Optional[Any] = None
        self._message_queue: asyncio.Queue[Message] = asyncio.Queue()

    async def connect(self) -> None:
        """Connect to Discord."""
        try:
            import discord
        except ImportError:
            raise ImportError("discord.py is required for Discord channel")

        self._status = ChannelStatus.CONNECTING

        # Setup client intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.messages = True

        self._client = discord.Client(intents=intents)

        @self._client.event
        async def on_ready():
            logger.info(f"Connected to Discord as {self._client.user}")
            self._status = ChannelStatus.CONNECTED

        @self._client.event
        async def on_message(message):
            # Ignore own messages
            if message.author == self._client.user:
                return

            # Only listen to configured channel
            if message.channel.id != self._channel_id:
                return

            msg = Message(
                content=message.content,
                channel="discord",
                sender=SenderType.USER.value,
                metadata={
                    "author_id": str(message.author.id),
                    "author_name": message.author.name,
                    "message_id": str(message.id),
                },
            )
            await self._message_queue.put(msg)

        # Start client
        asyncio.create_task(self._client.start(self._token))

        # Wait for connection
        await self._client.wait_until_ready()

    async def disconnect(self) -> None:
        """Disconnect from Discord."""
        if self._client:
            await self._client.close()
        self._status = ChannelStatus.DISCONNECTED

    async def send(self, message: Message) -> bool:
        """Send a message to Discord.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        if not self._client or self._status != ChannelStatus.CONNECTED:
            return False

        try:
            channel = self._client.get_channel(self._channel_id)
            if channel:
                await channel.send(message.content)
                return True
        except Exception as e:
            logger.error(f"Failed to send to Discord: {e}")

        return False

    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from Discord.

        Yields:
            Messages from Discord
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
