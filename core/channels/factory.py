"""
Channel Factory

Factory for creating channel instances.
"""

from typing import Dict, Type, Optional
import logging

from .base import Channel, ChannelConfig
from .terminal import TerminalChannel

# Import channel implementations when available
try:
    from .discord import DiscordChannel
    DISCORD_AVAILABLE = True
except ImportError:
    DISCORD_AVAILABLE = False

try:
    from .telegram import TelegramChannel
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

try:
    from .whatsapp import WhatsAppChannel
    WHATSAPP_AVAILABLE = True
except ImportError:
    WHATSAPP_AVAILABLE = False

logger = logging.getLogger(__name__)


class ChannelFactory:
    """Factory for creating channel instances."""

    _channels: Dict[str, Type[Channel]] = {
        "terminal": TerminalChannel,
    }

    @classmethod
    def register(cls, name: str, channel_class: Type[Channel]) -> None:
        """Register a channel type.

        Args:
            name: Channel name
            channel_class: Channel class
        """
        cls._channels[name] = channel_class
        logger.info(f"Registered channel type: {name}")

    @classmethod
    def create(cls, config: ChannelConfig) -> Optional[Channel]:
        """Create a channel instance.

        Args:
            config: Channel configuration

        Returns:
            Channel instance or None if type not found
        """
        name = config.name.lower()

        # Check if available
        if name == "discord" and not DISCORD_AVAILABLE:
            logger.warning("Discord channel not available (discord.py not installed)")
            return None
        elif name == "telegram" and not TELEGRAM_AVAILABLE:
            logger.warning("Telegram channel not available (python-telegram-bot not installed)")
            return None
        elif name == "whatsapp" and not WHATSAPP_AVAILABLE:
            logger.warning("WhatsApp channel not available (twilio not installed)")
            return None

        channel_class = cls._channels.get(name)
        if channel_class:
            return channel_class(config)

        logger.warning(f"Unknown channel type: {name}")
        return None

    @classmethod
    def available_channels(cls) -> list[str]:
        """Get list of available channel types.

        Returns:
            List of channel type names
        """
        available = ["terminal"]
        if DISCORD_AVAILABLE:
            available.append("discord")
        if TELEGRAM_AVAILABLE:
            available.append("telegram")
        if WHATSAPP_AVAILABLE:
            available.append("whatsapp")
        return available


# Register available channels
if DISCORD_AVAILABLE:
    ChannelFactory.register("discord", DiscordChannel)
if TELEGRAM_AVAILABLE:
    ChannelFactory.register("telegram", TelegramChannel)
if WHATSAPP_AVAILABLE:
    ChannelFactory.register("whatsapp", WhatsAppChannel)
