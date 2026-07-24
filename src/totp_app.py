import json
import os

from textual.app import App

from totp_encrypted_storage import TOTPEncryptedStorage
from ui_theme import PALETTE
from version import __version__


class TOTPApp(App):
    """Main TOTP application - Textual App."""

    CSS = f"""
    Screen {{
        background: {PALETTE['bg']};
    }}
    """

    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.storage = TOTPEncryptedStorage()
        self.language = "en"
        self.translations = {}
        self.load_language(self.language)

    def on_mount(self) -> None:
        from screens.main_menu import MainMenuScreen
        self.push_screen(MainMenuScreen())

    def load_language(self, lang_code):
        try:
            with open(f"src/lang_{lang_code}.json", "r", encoding="utf-8") as f:
                self.translations = json.load(f)
        except FileNotFoundError:
            with open("src/lang_en.json", "r", encoding="utf-8") as f:
                self.translations = json.load(f)

    def get_text(self, key):
        return self.translations.get(key, key)

    def set_language(self, lang_code):
        self.language = lang_code
        self.load_language(lang_code)

    def menu_items(self):
        return [
            ("1", self.get_text("menu_option_1")),
            ("2", self.get_text("menu_option_2")),
            ("3", self.get_text("menu_option_3")),
            ("4", self.get_text("menu_option_4")),
            ("5", self.get_text("menu_option_5")),
            ("6", "Options"),
            ("7", self.get_text("menu_option_7")),
            ("0", self.get_text("menu_option_0")),
        ]

    def _submit_add_key(self, name, secret):
        if not name.strip():
            return False, self.get_text("error_empty_name")
        if not secret.strip():
            return False, self.get_text("error_empty_secret")
        if not self.storage.validate_secret(secret):
            return False, self.get_text("error_invalid_secret")
        success = self.storage.add_key(name, secret)
        if success:
            return True, f"Successfully added key: {name}"
        else:
            return False, self.get_text("error_duplicate_key").format(name=name)
