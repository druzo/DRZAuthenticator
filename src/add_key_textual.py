"""Textual-based Add Authentication Key screen for DRZAuthenticator."""

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Button, DataTable, Footer, Input, Label

from ui_theme import PALETTE


class AddKeyApp(App):
    """Form screen for adding a new TOTP key.

    Native Textual widgets provide Tab navigation, blinking cursor,
    full text editing and clipboard support out of the box.
    """

    CSS = f"""
    Screen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #form {{
        width: 60;
        height: auto;
        background: {PALETTE['panel']};
        border: round {PALETTE['border']};
        padding: 1 2;
    }}
    #title {{
        text-align: center;
        text-style: bold;
        color: {PALETTE['sky']};
        margin-bottom: 1;
    }}
    DataTable {{
        height: auto;
        max-height: 10;
        margin-bottom: 1;
        background: {PALETTE['panel']};
    }}
    .field-label {{
        color: {PALETTE['lavender']};
        margin-top: 1;
    }}
    Input {{
        background: {PALETTE['panel_dim']};
        border: round {PALETTE['border']};
    }}
    Input:focus {{
        border: round {PALETTE['peach']};
    }}
    #submit {{
        margin-top: 1;
        width: 100%;
        background: {PALETTE['panel_dim']};
        color: {PALETTE['mint']};
        border: round {PALETTE['mint']};
    }}
    #submit:focus {{
        border: round {PALETTE['peach']};
        text-style: bold;
    }}
    #message {{
        margin-top: 1;
        height: auto;
        text-align: center;
    }}
    """

    BINDINGS = [
        Binding("escape", "quit", "Back"),
    ]

    def __init__(self, storage, get_text, submit):
        """`storage`: key storage; `get_text`: translation callable;
        `submit`: callable(name, secret) -> (success: bool, message: str)."""
        super().__init__()
        self.storage = storage
        self.get_text = get_text
        self.submit = submit

    def compose(self) -> ComposeResult:
        with Vertical(id="form"):
            yield Label(self.get_text("status_add_key"), id="title")
            yield DataTable(id="keys")
            yield Label(self.get_text("prompt_key_name"), classes="field-label")
            yield Input(id="name")
            yield Label(self.get_text("prompt_secret"), classes="field-label")
            yield Input(id="secret", password=True)
            yield Button(self.get_text("add_key_button"), id="submit")
            yield Label("", id="message")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#keys", DataTable)
        table.can_focus = False  # Tab cycle stays on form fields + button
        table.add_columns(
            self.get_text("table_header_name"),
            self.get_text("table_header_created"),
        )
        self._reload_keys()
        self.query_one("#name", Input).focus()

    def _reload_keys(self) -> None:
        table = self.query_one("#keys", DataTable)
        table.clear()
        for key in self.storage.get_keys():
            table.add_row(key["name"], key.get("created_at", "Unknown"))

    def _show_message(self, message: str, ok: bool) -> None:
        import re
        label = self.query_one("#message", Label)
        label.update(re.sub(r"\[/?[a-z_]+\]", "", message))
        label.styles.color = PALETTE["mint"] if ok else PALETTE["rose"]

    def _do_submit(self) -> None:
        name = self.query_one("#name", Input).value
        secret = self.query_one("#secret", Input).value
        success, message = self.submit(name, secret)
        if success:
            self.query_one("#name", Input).value = ""
            self.query_one("#secret", Input).value = ""
            self._reload_keys()
            self.query_one("#name", Input).focus()
        self._show_message(message, success)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit":
            self._do_submit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "name":
            self.query_one("#secret", Input).focus()
        else:
            self._do_submit()
