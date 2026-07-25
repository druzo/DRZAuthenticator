import json
import os

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label, LoadingIndicator, Static


def _icon_render_mode() -> str:
    """Read icon_render_mode from config.json. Default 'auto'."""
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            mode = json.load(f).get("icon_render_mode", "auto")
        return mode if mode in ("auto", "tgp", "sixel", "halfcell", "unicode") else "auto"
    except (OSError, json.JSONDecodeError):
        return "auto"


def _import_tui_image():
    """Import textual_image widget class with safety patches.

    - Patches get_cell_size: upstream crashes with ZeroDivisionError when the
      terminal reports columns=0 (dumb terminals, some ptys).
    - Honors icon_render_mode config to bypass auto-detection: some terminals
      (Warp, Konsole, WezTerm) answer the TGP probe but don't render
      textual_image's TGP placeholders -> invisible icons.
    """
    import textual_image._terminal as _ti_terminal

    _orig_get_cell_size = _ti_terminal.get_cell_size

    def _safe_get_cell_size():
        try:
            size = _orig_get_cell_size()
            if size.width > 0 and size.height > 0:
                return size
        except Exception:
            pass
        fallback = _ti_terminal.CellSize(10, 20)  # VT340 default
        setattr(_orig_get_cell_size, "_result", fallback)
        return fallback

    _ti_terminal.get_cell_size = _safe_get_cell_size

    from textual_image.widget import (
        Image as AutoImage,
        TGPImage,
        SixelImage,
        HalfcellImage,
        UnicodeImage,
    )

    return {
        "auto": AutoImage,
        "tgp": TGPImage,
        "sixel": SixelImage,
        "halfcell": HalfcellImage,
        "unicode": UnicodeImage,
    }[_icon_render_mode()]


try:
    TUIImage = _import_tui_image()
except Exception:
    TUIImage = None

from ui_theme import PALETTE


class PasswordRow(Widget):
    """Single password row with icon image, name, TOTP code, expiry bar, status."""

    can_focus = True

    DEFAULT_CSS = f"""
    PasswordRow {{
        layout: horizontal;
        height: 4;
        width: 100%;
        background: {PALETTE['panel']};
        padding: 0 1;
        margin-bottom: 1;
    }}
    PasswordRow:focus {{
        background: {PALETTE['panel_dim']};
    }}
    PasswordRow.compact {{
        height: 1;
    }}
    PasswordRow.compact #pw-icon {{
        display: none;
    }}
    #pw-icon {{
        width: 4;
        height: 4;
        margin-right: 1;
        content-align: center middle;
    }}
    #pw-icon-img {{
        width: 4;
        height: 4;
    }}
    #pw-icon-loading {{
        width: 100%;
        height: 100%;
        color: {PALETTE['sky']};
    }}
    #pw-idx {{
        width: 3;
        height: 100%;
        text-align: right;
        content-align: center middle;
        color: {PALETTE['text_dim']};
        margin-right: 1;
    }}
    #pw-name {{
        width: 1fr;
        height: 100%;
        content-align: left middle;
        color: {PALETTE['lavender']};
        text-style: bold;
    }}
    #pw-code {{
        width: 10;
        height: 100%;
        text-align: center;
        content-align: center middle;
        color: {PALETTE['mint']};
    }}
    #pw-bar {{
        width: 24;
        height: 100%;
        text-align: center;
        content-align: center middle;
        color: {PALETTE['sky']};
    }}
    #pw-status {{
        width: 8;
        height: 100%;
        text-align: center;
        content-align: center middle;
        color: {PALETTE['gold']};
    }}
    """

    def __init__(self, row_index: int, key_name: str, key_uri: str = ""):
        super().__init__()
        self.row_index = row_index
        self.key_name = key_name
        self.key_uri = key_uri
        self._icon_widget = None
        # Determine if this row has an icon (and thus loading indicator)
        self._has_icon = bool(key_uri) and TUIImage is not None
        if not self._has_icon:
            self.add_class("compact")

    def compose(self) -> ComposeResult:
        # Icon widget: either TUIImage (when loaded) or LoadingIndicator (when loading)
        if self._has_icon:
            with Static(id="pw-icon"):
                yield LoadingIndicator(id="pw-icon-loading")
        else:
            yield Static(" ", id="pw-icon")
        yield Label(str(self.row_index + 1), id="pw-idx")
        yield Label(self.key_name, id="pw-name")
        yield Label(" ", id="pw-code")
        yield Label(" ", id="pw-bar")
        yield Label(" ", id="pw-status")

    def set_icon(self, path: str) -> None:
        """Set icon image from a PNG path (called from main thread)."""
        # Remove loading indicator and show image
        icon_container = self.query_one("#pw-icon", Static)
        icon_container.remove_children()
        if TUIImage is not None:
            self._icon_widget = TUIImage(id="pw-icon-img")
            icon_container.mount(self._icon_widget)
            self._icon_widget.image = path

    def set_compact(self) -> None:
        """Collapse row to height 1 and hide the icon (no image available)."""
        self.add_class("compact")
        try:
            self.query_one("#pw-icon", Static).remove_children()
        except Exception:
            pass

    def update_codes(self, password: str, bar: str, status: str) -> None:
        """Update the TOTP code, expiry bar, and status labels."""
        try:
            self.query_one("#pw-code", Label).update(password)
            self.query_one("#pw-bar", Label).update(bar)
            self.query_one("#pw-status", Label).update(status)
        except Exception:
            pass

    def on_click(self) -> None:
        self.focus()
