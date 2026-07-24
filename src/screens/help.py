from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Static

from ui_theme import PALETTE


class HelpScreen(Screen):
    """Help information display."""

    CSS = f"""
    HelpScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #container {{
        width: 70;
        height: auto;
        background: {PALETTE['panel']};
        border: round {PALETTE['border']};
        padding: 1 2;
        align: center middle;
    }}
    #header {{
        width: 100%;
        text-align: center;
        text-style: bold;
        color: {PALETTE['sky']};
        margin-bottom: 1;
    }}
    #help-text {{
        width: 100%;
        color: {PALETTE['mint']};
        margin-bottom: 1;
    }}
    #hint {{
        width: 100%;
        text-align: center;
        color: {PALETTE['text_dim']};
        text-style: italic;
        margin-top: 1;
    }}
    """

    BINDINGS = [
        Binding("escape", "back", "Back"),
        Binding("q", "back", "Back", show=False),
        Binding("enter", "back", "Back", show=False),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="container"):
            yield Static(self.app.get_text("status_help"), id="header")
            yield Static(self.app.get_text("help_text"), id="help-text")
            yield Static(self.app.get_text("nav_hint"), id="hint")
        yield Footer()

    def action_back(self) -> None:
        self.app.pop_screen()
