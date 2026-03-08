"""
Chat Box Widget

Display conversation history with message formatting.
"""

from textual.widgets import Static
from rich.text import Text
from datetime import datetime


class ChatBox(Static):
    """Widget for displaying chat messages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.messages = []

    def add_message(self, sender: str, content: str, timestamp: datetime | None = None) -> None:
        """Add a message to the chat box."""
        if timestamp is None:
            timestamp = datetime.now()

        self.messages.append({
            "sender": sender,
            "content": content,
            "timestamp": timestamp
        })

        self._refresh_display()

    def _refresh_display(self) -> None:
        """Refresh the display with all messages."""
        text = Text()

        for msg in self.messages:
            sender = msg["sender"]
            content = msg["content"]
            ts = msg["timestamp"].strftime("%H:%M:%S")

            # Color code by sender
            if sender == "user":
                text.append(f"[{ts}] You: ", style="bold cyan")
            elif sender == "agent":
                text.append(f"[{ts}] NextEvolution: ", style="bold green")
            elif sender == "system":
                text.append(f"[{ts}] System: ", style="bold yellow")
            else:
                text.append(f"[{ts}] {sender}: ", style="bold")

            text.append(f"{content}\n", style="default")

        self.update(text)
