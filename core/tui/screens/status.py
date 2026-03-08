"""
Status Screen

Real-time status monitoring for NextEvolution systems.
"""

from textual.screen import Screen
from textual.containers import Vertical, Horizontal
from textual.widgets import Header, Footer, Static, DataTable


class StatusScreen(Screen):
    """Status monitoring screen."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def compose(self):
        """Compose the status screen layout."""
        yield Header()
        yield Static("📊 System Status", id="status_title")

        with Vertical(id="status_content"):
            # Heartbeat status
            yield Static("💓 Heartbeat Status", classes="section_title")
            yield Static("Connected: Yes | Last: 2s ago | Credits: 100", id="heartbeat_status")

            # Evolution status
            yield Static("🧬 Evolution Status", classes="section_title")
            yield Static("Cycle: 42 | Last Outcome: success | Next: 5m", id="evolution_status")

            # Resource usage
            yield Static("⚡ Resources", classes="section_title")
            yield Static("Memory: 256MB | CPU: 15% | Threads: 4", id="resource_status")

            # Activity log
            yield Static("📝 Recent Activity", classes="section_title")
            yield DataTable(id="activity_table")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the activity table."""
        table = self.query_one("#activity_table", DataTable)
        table.add_column("Time", width=12)
        table.add_column("Event", width=30)
        table.add_column("Status", width=10)

        # Add sample data
        table.add_row("12:34:56", "Heartbeat sent", "✓")
        table.add_row("12:34:50", "Evolution cycle", "✓")
        table.add_row("12:34:45", "Gene published", "✓")
