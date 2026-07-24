import time

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, OptionList, Static
from textual.widgets.option_list import Option

from ui_theme import PALETTE


class LanguageScreen(Screen):
    """Language selection screen."""

    CSS = f"""
    LanguageScreen {{
        background: {PALETTE['bg']};
        align: center middle;
    }}
    #container {{
        width: 50;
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
    #status {{
        width: 100%;
        text-align: center;
        margin-top: 1;
        height: auto;
    }}
    """

    BINDINGS = [
        Binding("escape", "back", "Back"),
    ]

    LANGUAGES = [
        ("en", "English"),
        ("pt", "Portugues"),
        ("es", "Espanol"),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="container"):
            yield Static("Select Language / Idioma / Idioma", id="header")
            yield OptionList(id="lang-options")
            yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        option_list = self.query_one("#lang-options", OptionList)
        for code, name in self.LANGUAGES:
            option_list.add_option(Option(name))

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        code, name = self.LANGUAGES[event.option_index]
        self.app.set_language(code)
        status = self.query_one("#status", Static)
        if code == "en":
            status.update("Language changed to English")
        elif code == "pt":
            status.update("Idioma alterado para Portugues")
        elif code == "es":
            status.update("Idioma cambiado a Espanol")
        status.styles.color = PALETTE["mint"]

    def action_back(self) -> None:
        self.app.pop_screen()
