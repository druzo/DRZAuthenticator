from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Header, Static

from ui_theme import PALETTE


class KeyListScreen(Screen):
    """Read-only list of stored TOTP keys."""

    CSS = f"""
    KeyListScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #container {{
        width: 60;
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
    DataTable {{
        background: {PALETTE['panel']};
        width: 100%;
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
            yield Static(self.app.get_text("status_list_keys"), id="header")
            yield DataTable(id="keys")
            yield Static(self.app.get_text("nav_hint"), id="hint")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#keys", DataTable)
        table.add_columns(
            "#",
            self.app.get_text("table_header_name"),
            self.app.get_text("table_header_created"),
        )
        keys = self.app.storage.get_keys()
        for i, key in enumerate(keys):
            table.add_row(str(i + 1), key["name"], key.get("created_at", "Unknown"))

    def action_back(self) -> None:
        self.app.pop_screen()
