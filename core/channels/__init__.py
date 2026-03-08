"""
NextEvolution Channels Module

Multi-platform messaging channel integrations.
"""

from .base import Channel, ChannelConfig
from .factory import ChannelFactory
from .terminal import TerminalChannel

__all__ = [
    "Channel",
    "ChannelConfig",
    "ChannelFactory",
    "TerminalChannel",
]
