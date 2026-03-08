"""
Main Screen

Primary chat interface for interacting with NextEvolution.
"""

from textual.screen import Screen
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Footer, Input, Static, Button

from ..widgets.chat_box import ChatBox
from ..widgets.status_bar import StatusBar
from ..widgets.evolution_panel import EvolutionPanel


class MainScreen(Screen):
    """Main chat interface screen."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def compose(self):
        """Compose the main screen layout."""
        yield Header()

        with Horizontal():
            # Left side: Chat interface
            with Vertical(id="chat_container"):
                yield Static("💬 Conversation", id="chat_title")
                yield ChatBox(id="chat_box")
                with Horizontal(id="input_container"):
                    yield Input(placeholder="Type a message...", id="message_input")
                    yield Button("Send", id="send_button", variant="primary")

            # Right side: Status panels
            with Vertical(id="status_container"):
                yield StatusBar(id="status_bar")
                yield EvolutionPanel(id="evolution_panel")

        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "send_button":
            self._send_message()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission."""
        if event.input.id == "message_input":
            self._send_message()

    def _send_message(self) -> None:
        """Send the user's message."""
        input_box = self.query_one("#message_input", Input)
        message = input_box.value.strip()

        if message:
            chat_box = self.query_one("#chat_box", ChatBox)
            chat_box.add_message("user", message)
            input_box.value = ""

            # TODO: Process message and get response
            # For now, echo back
            chat_box.add_message("system", f"Received: {message}")
