"""
Channel Base

Abstract base class for messaging channels.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Dict, Any, Optional
from enum import Enum
import logging

from ..messaging.message import Message

logger = logging.getLogger(__name__)


class ChannelStatus(Enum):
    """Channel connection status."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


@dataclass
class ChannelConfig:
    """Channel configuration."""
    name: str
    enabled: bool = True
    config: Dict[str, Any] = None

    def __post_init__(self):
        if self.config is None:
            self.config = {}


class Channel(ABC):
    """Abstract base class for messaging channels."""

    def __init__(self, config: ChannelConfig):
        """Initialize channel.

        Args:
            config: Channel configuration
        """
        self.config = config
        self._status = ChannelStatus.DISCONNECTED
        self._running = False

    @property
    def status(self) -> ChannelStatus:
        """Get current channel status."""
        return self._status

    @property
    def is_connected(self) -> bool:
        """Check if channel is connected."""
        return self._status == ChannelStatus.CONNECTED

    @abstractmethod
    async def connect(self) -> None:
        """Connect to the channel."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the channel."""
        pass

    @abstractmethod
    async def send(self, message: Message) -> bool:
        """Send a message through this channel.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        pass

    @abstractmethod
    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from this channel.

        Yields:
            Messages received from the channel
        """
        pass

    async def start(self) -> None:
        """Start the channel."""
        if self._running:
            return

        self._running = True
        await self.connect()
        logger.info(f"Channel {self.config.name} started")

    async def stop(self) -> None:
        """Stop the channel."""
        self._running = False
        await self.disconnect()
        logger.info(f"Channel {self.config.name} stopped")

    def __repr__(self) -> str:
        """String representation."""
        return f"Channel(name={self.config.name}, status={self._status.value})"
