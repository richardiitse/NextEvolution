"""
NextEvolution TUI Application

Main Textual application class for NextEvolution terminal interface.
"""

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static
from textual.containers import Container, Horizontal
from rich.text import Text

from .screens.main import MainScreen
from .screens.status import StatusScreen
from .screens.evolution import EvolutionScreen
from .screens.channels import ChannelsScreen


class NextEvolutionApp(App):
    """NextEvolution TUI Application."""

    TITLE = "NextEvolution"
    SUB_TITLE = "Self-Evolving AI Entity"
    CSS_PATH = "styles.css"

    SCREENS = {
        "main": MainScreen,
        "status": StatusScreen,
        "evolution": EvolutionScreen,
        "channels": ChannelsScreen,
    }

    BINDINGS = [
        ("m", "push_screen('main')", "Main"),
        ("s", "push_screen('status')", "Status"),
        ("e", "push_screen('evolution')", "Evolution"),
        ("c", "push_screen('channels')", "Channels"),
        ("q", "app.quit", "Quit"),
        ("d", "toggle_dark", "Toggle Dark Mode"),
    ]

    def compose(self) -> ComposeResult:
        """Compose the UI."""
        yield Header()
        yield Container(
            Static(
                Text(
                    "🌱 NextEvolution - Self-Evolving AI Entity\n\n"
                    "Press M for Main | S for Status | E for Evolution | C for Channels",
                    justify="center",
                ),
                id="welcome",
            )
        )
        yield Footer()

    def on_mount(self) -> None:
        """Called when app is mounted."""
        # Start on main screen
        self.push_screen("main")

    def action_toggle_dark(self) -> None:
        """Toggle dark mode."""
        self.dark = not self.dark
