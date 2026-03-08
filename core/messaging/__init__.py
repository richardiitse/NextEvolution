"""
NextEvolution Messaging Module

Unified messaging system supporting multiple channels (terminal, Discord, Telegram, etc.)
"""

from .message import Message
from .manager import MessageManager

__all__ = ["Message", "MessageManager"]
