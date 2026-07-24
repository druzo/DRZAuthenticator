from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Center, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, OptionList, Static
from textual.widgets.option_list import Option

from ui_theme import PALETTE, render_banner
from version import __version__


class MainMenuScreen(Screen):
    """Main menu with animated banner and option list."""

    CSS = f"""
    MainMenuScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #banner {{
        width: auto;
        height: auto;
        margin-bottom: 1;
    }}
    #menu-container {{
        width: 50;
        height: auto;
        background: {PALETTE['panel']};
        border: round {PALETTE['border']};
        padding: 1 2;
        align: center middle;
    }}
    #menu-title {{
        width: 100%;
        text-align: center;
        text-style: bold;
        color: {PALETTE['sky']};
        margin-bottom: 1;
    }}
    OptionList {{
        background: {PALETTE['panel']};
        border: none;
        width: 100%;
    }}
    OptionList:focus {{
        border: none;
    }}
    OptionList > .option-list--option {{
        background: {PALETTE['panel']};
        color: {PALETTE['mint']};
    }}
    OptionList > .option-list--option-highlighted {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['peach']};
        text-style: bold;
    }}
    OptionList > .option-list--option-hovered {{
        background: {PALETTE['panel_dim']};
        color: {PALETTE['peach']};
    }}
    #version {{
        width: 100%;
        text-align: right;
        color: {PALETTE['lavender']};
        text-style: italic;
        margin-top: 1;
    }}
    #nav-hint {{
        width: 100%;
        text-align: center;
        color: {PALETTE['text_dim']};
        text-style: italic;
        margin-top: 1;
    }}
    """

    BINDINGS = [
        Binding("escape", "quit", "Quit"),
        Binding("0", "select_exit", "Exit", show=False),
    ]

    def __init__(self):
        super().__init__()
        self._phase = 0.0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield Static(id="banner")
        with Vertical(id="menu-container"):
            yield Static(self.app.get_text("menu_title"), id="menu-title")
            yield OptionList(id="menu-options")
            yield Static(self.app.get_text("nav_hint"), id="nav-hint")
            yield Static(f"Version: {__version__}", id="version")
        yield Footer()

    def on_mount(self) -> None:
        self._populate_options()
        self._update_banner()
        self.set_interval(0.25, self._tick_banner)

    def on_screen_resume(self) -> None:
        """Re-render translated text when returning to this screen."""
        self._refresh_texts()

    def _refresh_texts(self) -> None:
        self.query_one("#menu-title", Static).update(
            self.app.get_text("menu_title")
        )
        self.query_one("#nav-hint", Static).update(
            self.app.get_text("nav_hint")
        )
        option_list = self.query_one("#menu-options", OptionList)
        option_list.clear_options()
        self._populate_options()

    def _populate_options(self) -> None:
        option_list = self.query_one("#menu-options", OptionList)
        items = self.app.menu_items()
        for key, label in items:
            option_list.add_option(Option(f"  {key}. {label}"))

    def _tick_banner(self) -> None:
        self._phase = (self._phase + 0.08) % 1.0
        self._update_banner()

    def _update_banner(self) -> None:
        banner = self.query_one("#banner", Static)
        banner.update(render_banner(self._phase))

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        items = self.app.menu_items()
        key = items[event.option_index][0]
        self._dispatch(key)

    def action_select_exit(self) -> None:
        self._dispatch("0")

    def _dispatch(self, key: str) -> None:
        if key == "1":
            from screens.add_key import AddKeyScreen
            self.app.push_screen(AddKeyScreen())
        elif key == "2":
            from screens.passwords import PasswordScreen
            self.app.push_screen(PasswordScreen())
        elif key == "3":
            from screens.key_list import KeyListScreen
            self.app.push_screen(KeyListScreen())
        elif key == "4":
            from screens.remove_key import RemoveKeyScreen
            self.app.push_screen(RemoveKeyScreen())
        elif key == "5":
            from screens.help import HelpScreen
            self.app.push_screen(HelpScreen())
        elif key == "6":
            from screens.language import LanguageScreen
            self.app.push_screen(LanguageScreen())
        elif key == "7":
            from screens.import_key import ImportScreen
            self.app.push_screen(ImportScreen())
        elif key == "0":
            self.app.exit()
