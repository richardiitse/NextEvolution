"""
WhatsApp Channel

WhatsApp messaging integration using Twilio.
"""

import asyncio
from typing import AsyncIterator, Optional
import logging

from .base import Channel, ChannelConfig, ChannelStatus
from ..messaging.message import Message, SenderType

logger = logging.getLogger(__name__)


class WhatsAppChannel(Channel):
    """WhatsApp messaging channel via Twilio."""

    def __init__(self, config: ChannelConfig):
        """Initialize WhatsApp channel.

        Args:
            config: Channel configuration (must include account_sid, auth_token, and from_number)
        """
        super().__init__(config)

        self._account_sid = self.config.config.get("account_sid")
        self._auth_token = self.config.config.get("auth_token")
        self._from_number = self.config.config.get("from_number")
        self._to_number = self.config.config.get("to_number")

        required = [self._account_sid, self._auth_token, self._from_number, self._to_number]
        if not all(required):
            raise ValueError(
                "WhatsApp channel requires 'account_sid', 'auth_token', "
                "'from_number', and 'to_number' in config"
            )

        self._client: Optional[Any] = None
        self._message_queue: asyncio.Queue[Message] = asyncio.Queue()

    async def connect(self) -> None:
        """Connect to Twilio WhatsApp."""
        try:
            from twilio.rest import Client
        except ImportError:
            raise ImportError("twilio is required for WhatsApp channel")

        self._status = ChannelStatus.CONNECTING

        self._client = Client(self._account_sid, self._auth_token)

        # Verify connection
        try:
            account = self._client.api.accounts(self._account_sid).fetch()
            logger.info(f"Connected to Twilio account: {account.friendly_name}")
            self._status = ChannelStatus.CONNECTED
        except Exception as e:
            logger.error(f"Failed to connect to Twilio: {e}")
            self._status = ChannelStatus.ERROR
            raise

    async def disconnect(self) -> None:
        """Disconnect from Twilio."""
        # Twilio client doesn't need explicit disconnect
        self._client = None
        self._status = ChannelStatus.DISCONNECTED

    async def send(self, message: Message) -> bool:
        """Send a message to WhatsApp.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        if not self._client or self._status != ChannelStatus.CONNECTED:
            return False

        try:
            self._client.messages.create(
                body=message.content,
                from_=f"whatsapp:{self._from_number}",
                to=f"whatsapp:{self._to_number}",
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send to WhatsApp: {e}")
            return False

    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from WhatsApp.

        Note: This requires a webhook server to receive messages.
        For this implementation, messages must be pushed via webhook handler.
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

    async def handle_webhook(self, from_number: str, body: str) -> None:
        """Handle incoming webhook message.

        Args:
            from_number: Sender phone number
            body: Message content
        """
        msg = Message(
            content=body,
            channel="whatsapp",
            sender=SenderType.USER.value,
            metadata={
                "from_number": from_number,
            },
        )
        await self._message_queue.put(msg)
