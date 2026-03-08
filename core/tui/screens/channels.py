"""
Channels Screen

Manage messaging channels (Terminal, Discord, Telegram, WhatsApp).
"""

from textual.screen import Screen
from textual.containers import Vertical, Horizontal
from textual.widgets import Header, Footer, Static, Button, Switch


class ChannelsScreen(Screen):
    """Channel management screen."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def compose(self):
        """Compose the channels screen layout."""
        yield Header()
        yield Static("📡 Messaging Channels", id="channels_title")

        with Vertical(id="channels_content"):
            # Terminal channel (always active)
            yield Static("💻 Terminal (Active)", classes="channel_title")
            yield Static("Default terminal interface", classes="channel_desc")

            # Discord
            yield Static("🎮 Discord", classes="channel_title")
            with Horizontal(id="discord_row"):
                yield Switch(id="discord_switch")
                yield Static("Disconnected", id="discord_status")
                yield Button("Configure", id="discord_config", variant="default")

            # Telegram
            yield Static("✈️ Telegram", classes="channel_title")
            with Horizontal(id="telegram_row"):
                yield Switch(id="telegram_switch")
                yield Static("Disconnected", id="telegram_status")
                yield Button("Configure", id="telegram_config", variant="default")

            # WhatsApp
            yield Static("📱 WhatsApp", classes="channel_title")
            with Horizontal(id="whatsapp_row"):
                yield Switch(id="whatsapp_switch")
                yield Static("Disconnected", id="whatsapp_status")
                yield Button("Configure", id="whatsapp_config", variant="default")

        yield Footer()

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch toggle."""
        switch_id = event.switch.id
        value = event.value

        status_map = {
            "discord_switch": "discord_status",
            "telegram_switch": "telegram_status",
            "whatsapp_switch": "whatsapp_status",
        }

        if switch_id in status_map:
            status_elem = self.query_one(f"#{status_map[switch_id]}", Static)
            status_elem.update("Connected" if value else "Disconnected")
