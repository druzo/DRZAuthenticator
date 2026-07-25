import json
import os
import sys

from textual.app import App

from totp_encrypted_storage import TOTPEncryptedStorage
from ui_theme import PALETTE
from version import __version__

_CONFIG_FILE = "config.json"

# When frozen, lang files are at sys._MEIPASS/src/. When running from source,
# they're alongside this file.
if getattr(sys, 'frozen', False):
    _LANG_DIR = os.path.join(sys._MEIPASS, 'src')
else:
    _LANG_DIR = os.path.dirname(os.path.abspath(__file__))

_CONFIG_SCHEMA = {
    "language": {"type": str, "default": "en", "valid": ["en", "pt", "es"]},
    "icon_render_mode": {"type": str, "default": "auto", "valid": ["auto", "tgp", "sixel", "halfcell", "unicode"]},
}


def _validate_config(raw: dict) -> dict:
    """Validate config against schema. Returns config with defaults applied."""
    config = {}
    for key, spec in _CONFIG_SCHEMA.items():
        value = raw.get(key)
        if value is None or not isinstance(value, spec["type"]):
            config[key] = spec["default"]
        elif "valid" in spec and value not in spec["valid"]:
            config[key] = spec["default"]
        else:
            config[key] = value
    return config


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
        config = self._read_config()
        self.language = config["language"]
        self.translations = {}
        self.load_language(self.language)

    def on_mount(self) -> None:
        from screens.main_menu import MainMenuScreen
        self.push_screen(MainMenuScreen())

    def _read_config(self):
        """Read config file, validate, and return with defaults applied."""
        try:
            with open(_CONFIG_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, json.JSONDecodeError):
            raw = {}
        return _validate_config(raw)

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
            ("0", self.get_text("menu_option_0")),
        ]

    def _submit_add_key(self, name, secret, key_uri=""):
        return self.storage.add_key_validated(name, secret, key_uri=key_uri, get_text=self.get_text)
