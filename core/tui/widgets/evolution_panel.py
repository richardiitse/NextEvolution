"""
Evolution Panel Widget

Display recent evolution activity.
"""

from textual.widgets import Static
from rich.text import Text


class EvolutionPanel(Static):
    """Widget for displaying evolution activity."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.recent_events = []

    def add_event(self, event_type: str, description: str, outcome: str = "success") -> None:
        """Add an evolution event."""
        self.recent_events.append({
            "type": event_type,
            "description": description,
            "outcome": outcome
        })

        # Keep only last 10 events
        if len(self.recent_events) > 10:
            self.recent_events = self.recent_events[-10:]

        self._refresh_display()

    def _refresh_display(self) -> None:
        """Refresh the display with recent events."""
        text = Text()
        text.append("🧬 Recent Evolution Activity\n\n", style="bold")

        if not self.recent_events:
            text.append("No recent activity", style="dim")
        else:
            for event in reversed(self.recent_events[-5:]):
                # Icon based on outcome
                if event["outcome"] == "success":
                    icon = "✓"
                    style = "green"
                elif event["outcome"] == "partial":
                    icon = "~"
                    style = "yellow"
                else:
                    icon = "✗"
                    style = "red"

                text.append(f"{icon} ", style=f"bold {style}")
                text.append(f"{event['description']}\n", style="default")

        self.update(text)
