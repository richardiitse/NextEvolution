"""
Status Bar Widget

Display real-time status information.
"""

from textual.widgets import Static
from rich.text import Text
from datetime import datetime


class StatusBar(Static):
    """Widget for displaying status information."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.heartbeat_active = False
        self.evolution_active = False
        self.credits = 0
        self.cycle_count = 0

    def set_heartbeat(self, active: bool, credits: int = 0) -> None:
        """Update heartbeat status."""
        self.heartbeat_active = active
        self.credits = credits
        self._refresh()

    def set_evolution(self, active: bool, cycle_count: int = 0) -> None:
        """Update evolution status."""
        self.evolution_active = active
        self.cycle_count = cycle_count
        self._refresh()

    def _refresh(self) -> None:
        """Refresh the status display."""
        text = Text()

        # Heartbeat status
        if self.heartbeat_active:
            text.append("💓 ", style="bold green")
        else:
            text.append("💔 ", style="bold red")

        # Evolution status
        if self.evolution_active:
            text.append("🧬 ", style="bold green")
        else:
            text.append("🧬 ", style="bold yellow")

        # Stats
        text.append(f"Credits: {self.credits} | ", style="default")
        text.append(f"Cycle: {self.cycle_count} | ", style="default")
        text.append(f"Time: {datetime.now().strftime('%H:%M:%S')}", style="dim")

        self.update(text)
