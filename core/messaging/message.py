"""
Message Data Class

Core message structure for NextEvolution messaging system.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional
from enum import Enum
import uuid


class SenderType(Enum):
    """Types of message senders."""
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"
    CHANNEL = "channel"


class ChannelType(Enum):
    """Supported channel types."""
    TERMINAL = "terminal"
    DISCORD = "discord"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    SLACK = "slack"


@dataclass
class Message:
    """Core message data structure."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""
    channel: str = ChannelType.TERMINAL.value
    sender: str = SenderType.USER.value
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Optional fields
    reply_to: Optional[str] = None
    thread_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "id": self.id,
            "content": self.content,
            "channel": self.channel,
            "sender": self.sender,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
            "reply_to": self.reply_to,
            "thread_id": self.thread_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        elif timestamp is None:
            timestamp = datetime.now()

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            content=data.get("content", ""),
            channel=data.get("channel", ChannelType.TERMINAL.value),
            sender=data.get("sender", SenderType.USER.value),
            timestamp=timestamp,
            metadata=data.get("metadata", {}),
            reply_to=data.get("reply_to"),
            thread_id=data.get("thread_id"),
        )

    def __repr__(self) -> str:
        """String representation of message."""
        return f"Message(id={self.id[:8]}..., sender={self.sender}, channel={self.channel})"
