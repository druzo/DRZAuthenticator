import time

import pyperclip
import pyotp
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, DataTable, Footer, Header, Label, Static

from ui_theme import PALETTE


class ConfirmDeleteScreen(ModalScreen[bool]):
    """Modal confirmation dialog for key deletion."""

    CSS = f"""
    ConfirmDeleteScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #dialog {{
        width: 50;
        height: auto;
        background: {PALETTE['panel']};
        border: round {PALETTE['rose']};
        padding: 2 3;
        align: center middle;
    }}
    #question {{
        width: 100%;
        text-align: center;
        color: {PALETTE['peach']};
        text-style: bold;
        margin-bottom: 2;
    }}
    .btn-row {{
        width: 100%;
        height: 3;
        align: center middle;
    }}
    Button {{
        width: 15;
        margin: 0 1;
    }}
    #yes {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['mint']};
        border: round {PALETTE['mint']};
    }}
    #no {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['rose']};
        border: round {PALETTE['rose']};
    }}
    """

    BINDINGS = [
        Binding("y", "confirm_yes", "Yes", show=False),
        Binding("s", "confirm_yes", "Yes", show=False),
        Binding("n", "confirm_no", "No", show=False),
        Binding("escape", "confirm_no", "No", show=False),
    ]

    def __init__(self, name: str):
        super().__init__()
        self._name = name

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(
                self.app.get_text("delete_confirm_question").format(name=self._name),
                id="question",
            )
            with Vertical(classes="btn-row"):
                yield Button(self.app.get_text("delete_confirm_yes"), id="yes")
                yield Button(self.app.get_text("delete_confirm_no"), id="no")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "yes":
            self.dismiss(True)
        else:
            self.dismiss(False)

    def action_confirm_yes(self) -> None:
        self.dismiss(True)

    def action_confirm_no(self) -> None:
        self.dismiss(False)


class PasswordScreen(Screen):
    """Live-updating TOTP password display."""

    CSS = f"""
    PasswordScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #container {{
        width: 80;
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
        Binding("e", "edit_key", "Edit"),
        Binding("delete", "delete_key", "Delete"),
    ]

    def __init__(self):
        super().__init__()
        self._feedback = None  # None | "copied" | "failed" | "edit_success" | "delete_success" | "delete_failed"
        self._feedback_time = 0.0
        self._feedback_msg = ""
        self._prev_names = []
        self._cached_keys = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="container"):
            yield Static(id="header")
            yield DataTable(id="passwords")
            yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#header", Static).update(
            self.app.get_text("status_show_passwords_dynamic")
        )
        table = self.query_one("#passwords", DataTable)
        table.cursor_type = "row"
        self._cached_keys = self.app.storage.get_keys()
        self._rebuild_table()
        table.focus()
        self.set_interval(0.25, self._tick)

    def _tick(self) -> None:
        self._cached_keys = self.app.storage.get_keys()
        self._rebuild_table()

    def _rebuild_table(self) -> None:
        keys = self._cached_keys
        table = self.query_one("#passwords", DataTable)

        current_names = [k["name"] for k in keys]
        # Rebuild structure when row count changes OR names changed
        if table.row_count != len(keys) or current_names != self._prev_names:
            self._prev_names = current_names
            table.clear(columns=True)
            table.add_columns(
                "#",
                self.app.get_text("table_header_name"),
                self.app.get_text("table_header_password"),
                self.app.get_text("table_header_expires"),
                self.app.get_text("table_header_status"),
            )
            for i, key in enumerate(keys):
                table.add_row(str(i + 1), key["name"], "", "", "")

        now = time.time()
        remaining = 30 - (int(now) % 30)
        bar_len = 16
        filled = int(bar_len * remaining / 30)
        bar = "[" + "\u2588" * filled + "\u2591" * (bar_len - filled) + f"] {remaining:02d}s"
        status = (
            self.app.get_text("table_cell_valid")
            if remaining > 0
            else self.app.get_text("table_cell_expired")
        )

        for i, key in enumerate(keys):
            try:
                password = pyotp.TOTP(key["secret"]).now()
                table.update_cell_at((i, 2), password)
                table.update_cell_at((i, 3), bar)
                table.update_cell_at((i, 4), status)
            except Exception:
                table.update_cell_at((i, 2), "Error")

        self._update_hint()

    def _update_hint(self) -> None:
        hint = self.query_one("#hint", Static)
        keys = self._cached_keys
        if not keys:
            hint.update(self.app.get_text("error_no_keys_found"))
            hint.styles.color = PALETTE["gold"]
            return
        recent = self._feedback_time and time.time() - self._feedback_time < 3.0
        if recent and self._feedback == "edit_success":
            hint.update(self._feedback_msg)
            hint.styles.color = PALETTE["mint"]
        elif recent and self._feedback == "copied":
            hint.update(self.app.get_text("clipboard_copied"))
            hint.styles.color = PALETTE["mint"]
        elif recent and self._feedback == "failed":
            hint.update(self.app.get_text("clipboard_failed"))
            hint.styles.color = PALETTE["rose"]
        elif recent and self._feedback == "delete_success":
            hint.update(self._feedback_msg)
            hint.styles.color = PALETTE["mint"]
        elif recent and self._feedback == "delete_failed":
            hint.update(self._feedback_msg)
            hint.styles.color = PALETTE["rose"]
        else:
            hint.update(self.app.get_text("password_select_hint"))
            hint.styles.color = PALETTE["text_dim"]

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Enter pressed on a row -> copy that password."""
        keys = self._cached_keys
        row = event.cursor_row
        if not keys or row >= len(keys):
            return
        try:
            password = pyotp.TOTP(keys[row]["secret"]).now()
        except Exception:
            return
        if self._clipboard_copy(password):
            self._feedback = "copied"
        else:
            self._feedback = "failed"
        self._feedback_time = time.time()
        self._update_hint()

    @staticmethod
    def _clipboard_copy(text: str) -> bool:
        """Copy with paste-back verification and retry.

        xclip/xsel can silently fail or race on Linux; verify by reading
        the clipboard back and retry up to 3 times.
        """
        for _ in range(3):
            try:
                pyperclip.copy(text)
                if pyperclip.paste() == text:
                    return True
            except Exception:
                pass
            time.sleep(0.05)
        return False

    def action_edit_key(self) -> None:
        """Open edit screen for the selected key."""
        from screens.edit_key import EditKeyScreen

        keys = self._cached_keys
        table = self.query_one("#passwords", DataTable)
        row = table.cursor_row
        if not keys or row is None or row >= len(keys):
            return
        self.app.push_screen(
            EditKeyScreen(row, keys[row]["name"]),
            callback=self._on_edit_complete,
        )

    def _on_edit_complete(self, result: dict | None) -> None:
        if result and result.get("name"):
            self._cached_keys = self.app.storage.get_keys()
            self._prev_names = []
            self._rebuild_table()
            if result.get("msg"):
                self._feedback = "edit_success"
                self._feedback_msg = result["msg"]
                self._feedback_time = time.time()

    def action_delete_key(self) -> None:
        """Delete the selected key after confirmation."""
        keys = self._cached_keys
        table = self.query_one("#passwords", DataTable)
        row = table.cursor_row
        if not keys or row is None or row >= len(keys):
            return
            
        name = keys[row]["name"]

        def on_confirm(remove: bool) -> None:
            if remove:
                if self.app.storage.remove_key(name):
                    self._feedback = "delete_success"
                    self._feedback_msg = self.app.get_text("delete_success").format(name=name)
                else:
                    self._feedback = "delete_failed"
                    self._feedback_msg = self.app.get_text("delete_failed").format(name=name)
                self._feedback_time = time.time()
                self._cached_keys = self.app.storage.get_keys()
                self._prev_names = []
                self._rebuild_table()

        self.app.push_screen(ConfirmDeleteScreen(name), on_confirm)

    def action_back(self) -> None:
        self.app.pop_screen()
