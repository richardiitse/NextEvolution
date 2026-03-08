"""
Base Handler

Abstract base class for message channel handlers.
"""

from abc import ABC, abstractmethod
from typing import AsyncIterator
import logging

from ..message import Message

logger = logging.getLogger(__name__)


class BaseHandler(ABC):
    """Abstract base class for channel handlers."""

    def __init__(self, channel: str):
        """Initialize handler.

        Args:
            channel: Channel name/identifier
        """
        self.channel = channel
        self._running = False

    @abstractmethod
    async def start(self) -> None:
        """Start the handler.

        This should initialize connections and start listening for messages.
        """
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Stop the handler.

        This should close connections and cleanup resources.
        """
        pass

    @abstractmethod
    async def send(self, message: Message) -> None:
        """Send a message through this channel.

        Args:
            message: Message to send
        """
        pass

    @abstractmethod
    async def receive(self) -> AsyncIterator[Message]:
        """Receive messages from this channel.

        Yields:
            Messages received from the channel
        """
        pass

    @property
    def is_running(self) -> bool:
        """Check if handler is running."""
        return self._running
