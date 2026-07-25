from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label

from ui_theme import PALETTE


class ImportScreen(Screen):
    """Import key from otpauth URI or QR code."""

    CSS = f"""
    ImportScreen {{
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
        Binding("escape", "back", "Back"),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="form"):
            yield Label(self.app.get_text("import_title"), id="title")
            yield Label(self.app.get_text("prompt_uri"), classes="field-label")
            yield Input(id="uri", placeholder="otpauth://totp/...")
            yield Button(self.app.get_text("import_button"), id="submit")
            yield Label("", id="message")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#uri", Input).focus()

    def _show_message(self, message: str, ok: bool) -> None:
        import re
        label = self.query_one("#message", Label)
        label.update(re.sub(r"\[/?[a-z_]+\]", "", message))
        label.styles.color = PALETTE["mint"] if ok else PALETTE["rose"]

    def _do_import(self) -> None:
        uri = self.query_one("#uri", Input).value.strip()
        if not uri:
            self._show_message(self.app.get_text("error_no_uri"), False)
            return

        try:
            from pyotp import parse_uri

            totp = parse_uri(uri)
            name = totp.name
            secret = totp.secret

            if not name:
                name = secret[:8]

            success = self.app.storage.add_key(name, secret)
            if success:
                self._show_message(
                    self.app.get_text("import_success").format(name=name), True
                )
                self.query_one("#uri", Input).value = ""
            else:
                self._show_message(self.app.get_text("error_import_exists"), False)
        except ImportError:
            self._show_message(self.app.get_text("error_pyotp_required"), False)
        except Exception as e:
            self._show_message(
                self.app.get_text("error_import_generic").format(error=e), False
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit":
            self._do_import()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self._do_import()

    def action_back(self) -> None:
        self.app.pop_screen()
