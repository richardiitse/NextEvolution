"""
Protocol Envelope Implementation

This module provides the ProtocolEnvelope class and builder function for creating
GEP-A2A protocol messages with proper structure and identification.
"""

import time
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import pathlib


# Persistent node ID storage path
_NODE_ID_PATH = pathlib.Path(".omc/evomap/node_id")


def _generate_message_id() -> str:
    """Generate a unique message ID using timestamp and random bytes."""
    return f"msg_{int(time.time() * 1000)}_{secrets.token_hex(4)}"


def _get_or_generate_node_id() -> str:
    """
    Get the persistent node ID, generating one if it doesn't exist.

    The node ID is generated once and persisted to .omc/evomap/node_id
    to maintain identity across sessions.

    Returns:
        str: The node ID in format "node_<hex>"
    """
    if _NODE_ID_PATH.exists():
        return _NODE_ID_PATH.read_text().strip()

    node_id = f"node_{secrets.token_hex(8)}"
    _NODE_ID_PATH.parent.mkdir(parents=True, exist_ok=True)
    _NODE_ID_PATH.write_text(node_id)
    return node_id


@dataclass
class ProtocolEnvelope:
    """
    A GEP-A2A protocol envelope containing message metadata and payload.

    Attributes:
        protocol: Protocol identifier (e.g., "GEP-A2A")
        protocol_version: Version string (e.g., "1.0")
        message_type: Type of message (e.g., "hello", "heartbeat", "publish")
        message_id: Unique message identifier
        sender_id: Node ID of the sender
        timestamp: ISO 8601 UTC timestamp
        payload: Message payload (any JSON-serializable data)
    """

    protocol: str
    protocol_version: str
    message_type: str
    message_id: str = field(default_factory=_generate_message_id)
    sender_id: str = field(default_factory=_get_or_generate_node_id)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert the envelope to a dictionary for JSON serialization."""
        return {
            "protocol": self.protocol,
            "protocol_version": self.protocol_version,
            "message_type": self.message_type,
            "message_id": self.message_id,
            "sender_id": self.sender_id,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProtocolEnvelope":
        """Create an envelope from a dictionary."""
        return cls(
            protocol=data["protocol"],
            protocol_version=data["protocol_version"],
            message_type=data["message_type"],
            message_id=data.get("message_id", _generate_message_id()),
            sender_id=data.get("sender_id", _get_or_generate_node_id()),
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            payload=data.get("payload", {}),
        )


def build_envelope(
    message_type: str,
    payload: Dict[str, Any],
    protocol: str = "GEP-A2A",
    protocol_version: str = "1.0",
    sender_id: Optional[str] = None,
) -> ProtocolEnvelope:
    """
    Build a protocol envelope with the given parameters.

    Args:
        message_type: Type of message (e.g., "hello", "heartbeat", "publish")
        payload: Message payload data
        protocol: Protocol identifier (default: "GEP-A2A")
        protocol_version: Protocol version (default: "1.0")
        sender_id: Optional sender ID (uses persistent node ID if not provided)

    Returns:
        ProtocolEnvelope: The constructed envelope
    """
    return ProtocolEnvelope(
        protocol=protocol,
        protocol_version=protocol_version,
        message_type=message_type,
        sender_id=sender_id or _get_or_generate_node_id(),
        payload=payload,
    )
