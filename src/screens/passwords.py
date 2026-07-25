import threading
import time

import pyperclip
import pyotp
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Footer, Header, Label, Static

from icon_fetcher import fetch_icon, cached_icon_path
from screens.password_row import PasswordRow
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
    """Live-updating TOTP password display with icon widgets."""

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
    #col-header {{
        height: 1;
        width: 100%;
        padding: 0 1;
        background: {PALETTE['panel']};
    }}
    #col-header .ch {{
        color: {PALETTE['text_dim']};
        text-style: bold;
    }}
    #ch-idx {{ width: 3; text-align: right; margin-right: 1; }}
    #ch-icon {{ width: 4; margin-right: 1; }}
    #ch-name {{ width: 1fr; }}
    #ch-code {{ width: 10; text-align: center; }}
    #ch-bar {{ width: 24; text-align: center; }}
    #ch-status {{ width: 8; text-align: center; }}
    #rows {{
        height: auto;
        max-height: 40;
        background: {PALETTE['panel']};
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
        Binding("enter", "copy_password", "Copy", show=False),
        Binding("up", "focus_previous", "Up", show=False, priority=True),
        Binding("down", "focus_next", "Down", show=False, priority=True),
    ]

    def __init__(self):
        super().__init__()
        self._feedback = None
        self._feedback_time = 0.0
        self._feedback_msg = ""
        self._prev_names = []
        self._cached_keys = []
        self._icon_paths: dict[str, str] = {}  # key_uri -> cached PNG path
        self._fetching: set[str] = set()
        self._failed_icons: set[str] = set()

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="container"):
            yield Static(id="header")
            with Horizontal(id="col-header"):
                yield Label(str(self.app.get_text("table_header_icon")), id="ch-icon", classes="ch")
                yield Label("#", id="ch-idx", classes="ch")
                yield Label(self.app.get_text("table_header_name"), id="ch-name", classes="ch")
                yield Label(self.app.get_text("table_header_password"), id="ch-code", classes="ch")
                yield Label(self.app.get_text("table_header_expires"), id="ch-bar", classes="ch")
                yield Label(self.app.get_text("table_header_status"), id="ch-status", classes="ch")
            with VerticalScroll(id="rows"):
                pass
            yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#header", Static).update(
            self.app.get_text("status_show_passwords_dynamic")
        )
        self._cached_keys = self.app.storage.get_keys()
        self._rebuild_rows()
        self._update_hint()
        self.set_interval(0.25, self._tick)

    def _tick(self) -> None:
        self._cached_keys = self.app.storage.get_keys()
        current_names = [k["name"] for k in self._cached_keys]
        if current_names != self._prev_names:
            self._rebuild_rows()
        else:
            self._update_codes()
        self._update_hint()

    def _rebuild_rows(self) -> None:
        keys = self._cached_keys
        self._prev_names = [k["name"] for k in keys]

        scroll = self.query_one("#rows", VerticalScroll)
        scroll.remove_children()

        rows = []
        for i, key in enumerate(keys):
            key_uri = key.get("key_uri", "")
            rows.append(PasswordRow(i, key["name"], key_uri))

        if rows:
            scroll.mount_all(rows)
            self.call_after_refresh(self._on_rows_mounted, rows)

    def _on_rows_mounted(self, rows) -> None:
        """Called after rows are in the DOM: set icons, focus, codes."""
        keys = self._cached_keys
        for i, row in enumerate(rows):
            if i < len(keys):
                key_uri = keys[i].get("key_uri", "")
                self._maybe_fetch_icon(key_uri, row)
        rows[0].focus()
        self._update_codes()

    def _maybe_fetch_icon(self, key_uri: str, row: PasswordRow | None = None) -> None:
        """Render icon from cache instantly, or start background fetch if missing.

        1. Cache hit (memory or disk) -> render immediately, no thread.
        2. Cache miss -> background thread downloads to cache dir.
        3. Download finish -> _on_icon_fetched renders into list.
        """
        if not key_uri:
            return
        # Failed previously in this session
        if key_uri in self._failed_icons:
            if row is not None:
                row.set_compact()
            return
        # Already resolved this session
        if key_uri in self._icon_paths:
            if row is not None:
                row.set_icon(self._icon_paths[key_uri])
            return
        # Disk cache hit -> render instantly, no thread
        cache_path = cached_icon_path(key_uri)
        if cache_path:
            self._icon_paths[key_uri] = cache_path
            if row is not None:
                row.set_icon(cache_path)
            return
        # Miss -> background download (guard against duplicate threads)
        if key_uri not in self._fetching:
            self._fetching.add(key_uri)
            self._start_icon_fetch(key_uri)

    def _update_codes(self) -> None:
        keys = self._cached_keys
        scroll = self.query_one("#rows", VerticalScroll)
        rows = list(scroll.query(PasswordRow))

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
            if i >= len(rows):
                break
            try:
                password = pyotp.TOTP(key["secret"]).now()
                rows[i].update_codes(password, bar, status)
            except Exception:
                rows[i].update_codes("Error", "", "")

            # Kick off icon fetch for keys without a resolved icon
            self._maybe_fetch_icon(key.get("key_uri", ""))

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

    def _start_icon_fetch(self, key_uri: str) -> None:
        """Fetch icon in background thread, update matching rows on completion."""
        def _worker():
            path = fetch_icon(key_uri)
            self.app.call_from_thread(self._on_icon_fetched, key_uri, path)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_icon_fetched(self, key_uri: str, path: str | None) -> None:
        """Called on main thread when icon fetch completes."""
        self._fetching.discard(key_uri)
        if not path:
            # Mark failed, compact all matching rows
            self._failed_icons.add(key_uri)
            scroll = self.query_one("#rows", VerticalScroll)
            for row in scroll.query(PasswordRow):
                if row.key_uri == key_uri:
                    row.set_compact()
            return
        self._icon_paths[key_uri] = path
        # Update all rows that have this URI
        scroll = self.query_one("#rows", VerticalScroll)
        for row in scroll.query(PasswordRow):
            if row.key_uri == key_uri:
                row.set_icon(path)

    def _get_focused_row(self) -> PasswordRow | None:
        scroll = self.query_one("#rows", VerticalScroll)
        for row in scroll.query(PasswordRow):
            if row.has_focus:
                return row
        return None

    def action_copy_password(self) -> None:
        """Copy password for the focused row."""
        keys = self._cached_keys
        row = self._get_focused_row()
        if row is None or row.row_index >= len(keys):
            return
        try:
            password = pyotp.TOTP(keys[row.row_index]["secret"]).now()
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
        from screens.edit_key import EditKeyScreen

        keys = self._cached_keys
        row = self._get_focused_row()
        if row is None or row.row_index >= len(keys):
            return
        self.app.push_screen(
            EditKeyScreen(row.row_index, keys[row.row_index]["name"], keys[row.row_index].get("key_uri", "")),
            callback=self._on_edit_complete,
        )

    def _on_edit_complete(self, result: dict | None) -> None:
        if result and result.get("name"):
            self._cached_keys = self.app.storage.get_keys()
            self._prev_names = []
            self._icon_paths.clear()
            self._failed_icons.clear()
            self._rebuild_rows()
            if result.get("msg"):
                self._feedback = "edit_success"
                self._feedback_msg = result["msg"]
                self._feedback_time = time.time()

    def action_delete_key(self) -> None:
        keys = self._cached_keys
        row = self._get_focused_row()
        if row is None or row.row_index >= len(keys):
            return
        name = keys[row.row_index]["name"]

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
                self._rebuild_rows()

        self.app.push_screen(ConfirmDeleteScreen(name), on_confirm)

    def action_focus_next(self) -> None:
        """Delegate to app's focus chain (Screen has no built-in action)."""
        self.app.action_focus_next()

    def action_focus_previous(self) -> None:
        """Delegate to app's focus chain (Screen has no built-in action)."""
        self.app.action_focus_previous()

    def action_back(self) -> None:
        self.app.pop_screen()
