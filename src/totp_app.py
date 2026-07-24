import json
import os

from textual.app import App

from totp_encrypted_storage import TOTPEncryptedStorage
from ui_theme import PALETTE
from version import __version__

_CONFIG_FILE = "config.json"
_LANG_DIR = os.path.dirname(os.path.abspath(__file__))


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
        config = self._read_config()
        if "language" in config:
            self.language = config["language"]
        self.load_language(self.language)

    def on_mount(self) -> None:
        from screens.main_menu import MainMenuScreen
        self.push_screen(MainMenuScreen())

    def _read_config(self):
        """Read config file, return empty dict on any error."""
        try:
            with open(_CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {}

    def load_language(self, lang_code):
        path = os.path.join(_LANG_DIR, f"lang_{lang_code}.json")
        if not os.path.exists(path):
            path = os.path.join(_LANG_DIR, "lang_en.json")
        with open(path, "r", encoding="utf-8") as f:
            self.translations = json.load(f)

    def get_text(self, key):
        return self.translations.get(key, key)

    def set_language(self, lang_code):
        self.language = lang_code
        self.load_language(lang_code)
        self.save_language_config()

    def save_language_config(self):
        """Save current language setting to config file."""
        try:
            config = self._read_config()
            config["language"] = self.language
            with open(_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except OSError:
            # Non-critical: app still works without persistence
            pass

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
