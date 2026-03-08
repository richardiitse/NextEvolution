"""
Evolution Screen

Display evolution history and genealogy of NextEvolution.
"""

from textual.screen import Screen
from textual.containers import Vertical
from textual.widgets import Header, Footer, Static, DataTable


class EvolutionScreen(Screen):
    """Evolution history screen."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def compose(self):
        """Compose the evolution screen layout."""
        yield Header()
        yield Static("🧬 Evolution History", id="evolution_title")

        with Vertical(id="evolution_content"):
            # Stats
            yield Static(
                "Total Cycles: 42 | Genes: 15 | Capsules: 8 | Events: 120",
                id="evolution_stats"
            )

            # History table
            yield DataTable(id="evolution_table")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the evolution table."""
        table = self.query_one("#evolution_table", DataTable)
        table.add_column("Cycle", width=8)
        table.add_column("Time", width=12)
        table.add_column("Outcome", width=15)
        table.add_column("Description", width=50)

        # Add sample data
        table.add_row("42", "12:34:56", "success", "Added new reflection capability")
        table.add_row("41", "12:29:45", "success", "Improved memory consolidation")
        table.add_row("40", "12:24:33", "partial", "Optimized learning rate")
        table.add_row("39", "12:19:21", "success", "Added TUI interface")
        table.add_row("38", "12:14:10", "failed", "Attempted multi-agent system")
