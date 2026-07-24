from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label

from ui_theme import PALETTE


class EditKeyScreen(Screen):
    """Form screen for editing a TOTP key name."""

    CSS = f"""
    EditKeyScreen {{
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
    #buttons {{
        margin-top: 1;
        width: 100%;
        height: auto;
    }}
    #back {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['rose']};
        border: round {PALETTE['rose']};
        width: 48%;
    }}
    #back:focus {{
        border: round {PALETTE['peach']};
        text-style: bold;
    }}
    #save {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['mint']};
        border: round {PALETTE['mint']};
        width: 48%;
    }}
    #save:focus {{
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

    def __init__(self, key_index: int, current_name: str, current_uri: str = ""):
        super().__init__()
        self.key_index = key_index
        self.current_name = current_name
        self.current_uri = current_uri

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="form"):
            yield Label(self.app.get_text("edit_key_title"), id="title")
            yield Label(self.app.get_text("prompt_edit_key_name"), classes="field-label")
            yield Input(self.current_name, id="name")
            yield Label(self.app.get_text("prompt_key_uri"), classes="field-label")
            yield Input(self.current_uri, id="key_uri")
            with Horizontal(id="buttons"):
                yield Button(self.app.get_text("edit_key_back_button"), id="back")
                yield Button(self.app.get_text("edit_key_button"), id="save")
            yield Label("", id="message")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#name", Input).focus()
        self.query_one("#name", Input).select_on_focus = False

    def _show_message(self, message: str, ok: bool) -> None:
        label = self.query_one("#message", Label)
        label.update(message)
        label.styles.color = PALETTE["mint"] if ok else PALETTE["rose"]

    def _do_save(self) -> None:
        new_name = self.query_one("#name", Input).value.strip()
        new_uri = self.query_one("#key_uri", Input).value.strip()
        if not new_name:
            self._show_message(self.app.get_text("error_empty_edit_name"), False)
            return

        name_changed = new_name != self.current_name
        uri_changed = new_uri != self.current_uri

        if not name_changed and not uri_changed:
            self.dismiss({"name": new_name, "msg": None})
            return

        if name_changed:
            success = self.app.storage.rename_key(self.current_name, new_name)
            if not success:
                self._show_message(
                    self.app.get_text("error_duplicate_name").format(name=new_name), False
                )
                return

        if uri_changed:
            target_name = new_name if name_changed else self.current_name
            self.app.storage.update_key_uri(target_name, new_uri)

        self.dismiss({"name": new_name, "msg": self.app.get_text("edit_key_success")})

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self._do_save()
        elif event.button.id == "back":
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "name":
            self._do_save()

    def action_back(self) -> None:
        self.dismiss(None)
