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
        Binding("n", "confirm_no", "No", show=False),
        Binding("escape", "confirm_no", "No", show=False),
    ]

    def __init__(self, name: str):
        super().__init__()
        self._name = name

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(f"Remove key: {self._name}?", id="question")
            with Vertical(classes="btn-row"):
                yield Button("Yes (y)", id="yes")
                yield Button("No (n)", id="no")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "yes":
            self.dismiss(True)
        else:
            self.dismiss(False)

    def action_confirm_yes(self) -> None:
        self.dismiss(True)

    def action_confirm_no(self) -> None:
        self.dismiss(False)


class RemoveKeyScreen(Screen):
    """Key removal screen with arrow-key selection."""

    CSS = f"""
    RemoveKeyScreen {{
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
    #status {{
        width: 100%;
        text-align: center;
        margin-top: 1;
        height: auto;
    }}
    """

    BINDINGS = [
        Binding("escape", "back", "Back"),
        Binding("q", "back", "Back", show=False),
        Binding("enter", "remove_selected", "Remove", show=False),
        Binding("up", "cursor_up", "Up", show=False),
        Binding("down", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
        Binding("j", "cursor_down", "Down", show=False),
    ]

    def __init__(self):
        super().__init__()
        self._selected = 0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="container"):
            yield Static(self.app.get_text("status_remove_key"), id="header")
            yield DataTable(id="keys")
            yield Static(self.app.get_text("prompt_remove_key"), id="hint")
            yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self._rebuild_table()

    def _rebuild_table(self) -> None:
        table = self.query_one("#keys", DataTable)
        table.clear(columns=True)
        table.add_columns(
            "#",
            self.app.get_text("table_header_name"),
            self.app.get_text("table_header_created"),
        )
        keys = self.app.storage.get_keys()
        for i, key in enumerate(keys):
            table.add_row(str(i + 1), key["name"], key.get("created_at", "Unknown"))

    def action_cursor_up(self) -> None:
        keys = self.app.storage.get_keys()
        if keys:
            self._selected = (self._selected - 1) % len(keys)

    def action_cursor_down(self) -> None:
        keys = self.app.storage.get_keys()
        if keys:
            self._selected = (self._selected + 1) % len(keys)

    def action_remove_selected(self) -> None:
        keys = self.app.storage.get_keys()
        if not keys or self._selected >= len(keys):
            return
        name = keys[self._selected]["name"]

        def on_confirm(remove: bool) -> None:
            if remove:
                if self.app.storage.remove_key(name):
                    status = self.query_one("#status", Static)
                    status.update(f"Removed: {name}")
                    status.styles.color = PALETTE["mint"]
                    self._rebuild_table()
                else:
                    status = self.query_one("#status", Static)
                    status.update(self.app.get_text("error_key_not_found").format(name=name))
                    status.styles.color = PALETTE["rose"]

        self.app.push_screen(ConfirmDeleteScreen(name), on_confirm)

    def action_back(self) -> None:
        self.app.pop_screen()
