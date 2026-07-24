import asyncio
import json
import os

import pytest

from totp_app import TOTPApp


@pytest.fixture
def app(tmp_path, monkeypatch):
    """TOTPApp with config isolated to tmp dir."""
    monkeypatch.setattr("totp_app._CONFIG_FILE", str(tmp_path / "config.json"))
    return TOTPApp()


def test_set_language_updates_translations(app):
    """set_language loads translations for selected language."""
    app.set_language("pt")
    assert app.language == "pt"
    assert app.translations
    pt_title = app.get_text("menu_title")

    app.set_language("es")
    es_title = app.get_text("menu_title")
    assert es_title != pt_title

    app.set_language("en")
    assert app.get_text("menu_title") != es_title


def test_set_language_persists_to_config(app, tmp_path):
    """set_language writes language choice to config file."""
    app.set_language("pt")
    config_path = tmp_path / "config.json"
    assert config_path.exists()
    with open(config_path, encoding="utf-8") as f:
        assert json.load(f)["language"] == "pt"


def test_language_restored_from_config(tmp_path, monkeypatch):
    """New app instance loads language saved in config."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({"language": "es"}), encoding="utf-8")
    monkeypatch.setattr("totp_app._CONFIG_FILE", str(config_file))
    app = TOTPApp()
    assert app.language == "es"


def test_menu_items_use_current_language(app):
    """menu_items reflects selected language."""
    en_items = [label for _, label in app.menu_items()]
    app.set_language("pt")
    pt_items = [label for _, label in app.menu_items()]
    assert en_items != pt_items


def test_main_menu_refreshes_after_language_change(tmp_path, monkeypatch):
    """UI test: selecting language updates main menu labels."""
    monkeypatch.setattr("totp_app._CONFIG_FILE", str(tmp_path / "config.json"))

    async def run():
        from types import SimpleNamespace

        from screens.language import LanguageScreen
        from screens.main_menu import MainMenuScreen
        from textual.widgets import OptionList

        app = TOTPApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            menu = app.screen
            assert isinstance(menu, MainMenuScreen)
            en_first = str(menu.query_one("#menu-options", OptionList).get_option_at_index(0).prompt)

            app.push_screen(LanguageScreen())
            await pilot.pause()
            lang_screen = app.screen
            lang_screen.on_option_list_option_selected(
                SimpleNamespace(option_index=1)
            )
            await pilot.pause()

            assert isinstance(app.screen, MainMenuScreen)
            pt_first = str(app.screen.query_one("#menu-options", OptionList).get_option_at_index(0).prompt)
            assert pt_first != en_first

    asyncio.run(run())
