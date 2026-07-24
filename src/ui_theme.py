"""UI theme and animated banner for DRZAuthenticator."""

import os
from typing import Optional

from rich.align import Align
from rich.box import ROUNDED
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

# Pastel palette on dark background
PALETTE = {
    "bg":          "#1E1E2E",
    "panel":       "#2A2A3C",
    "panel_dim":   "#232333",
    "border":      "#B4A7D6",  # lavender
    "lavender":    "#B4A7D6",
    "mint":        "#A8D8B9",
    "peach":       "#F5C6A5",
    "rose":        "#F4ACB7",
    "sky":         "#9BD1E5",
    "gold":        "#E8D895",
    "text_dim":    "#8A8AA0",
}

PASTEL_CYCLE = [
    PALETTE["lavender"],
    PALETTE["sky"],
    PALETTE["mint"],
    PALETTE["gold"],
    PALETTE["peach"],
    PALETTE["rose"],
]

# Build Rich theme mapping style-name -> color
THEME = Theme({
    "title":        f"bold {PALETTE['lavender']}",
    "subtitle":     f"italic {PALETTE['sky']}",
    "border":       PALETTE["border"],
    "panel_bg":     f"on {PALETTE['panel']}",
    "menu_item":    PALETTE["mint"],
    "menu_sel":     f"bold {PALETTE['peach']}",
    "menu_cursor":  f"bold {PALETTE['rose']}",
    "menu_dim":     PALETTE["text_dim"],
    "label":        PALETTE["lavender"],
    "value":        PALETTE["sky"],
    "ok":           f"bold {PALETTE['mint']}",
    "warn":         f"bold {PALETTE['gold']}",
    "err":          f"bold {PALETTE['rose']}",
    "hint":         f"italic {PALETTE['text_dim']}",
})

# ASCII-art "DRZ AUTHENTICATOR" — small variant (narrow terminals)
BANNER_ART_SMALL = [
    " ____  ____  _____",
    "|  _ \\/  _ \\| ____|",
    "| | | | | | |  _|  ",
    "| |_| | |_| | |___ ",
    "|____/|____/|_____|",
    "",
    "    _   _     ___ _   _ _____    ____ _   _ ___ _____ ____  ",
    "   / \\ | | | | _| \\ | |_   _|  / ___| | | / __|_   _/ ___| ",
    "  / _ \\| | | || ||  \\| | | |   | |   | |/ / /_  | | \\___ \\  ",
    " / ___ \\ |_| || || |\\  | | |   | |___|   / / /  | |  ___) | ",
    "/_/   \\_\\___/|___|_| \\_| |_|    \\____|_|_\\/_/   |_| |____/  ",
]

# ASCII-art "DRZ AUTHENTICATOR" — big block variant (wide terminals, ~130 cols)
BANNER_ART_BIG = [
    r"▀\▀\▀\   ▀\▀\▀\▀\ ▀\▀\▀\▀\      ▀\▀\▀\▀\ ▀\    ▀\ ▀\▀\▀\▀\ ▀\    ▀\ ▀\▀\▀\▀\ ▀\▀\  ▀\ ▀\▀\▀\▀\ ▀\ ▀\▀\▀\▀\ ▀\▀\▀\▀\ ▀\▀\▀\▀\ ▀\▀\▀\▀\ ▀\▀\▀" "\\",
    r"▀\    ▀\ ▀\    ▀\       ▀\      ▀\    ▀\ ▀\    ▀\    ▀\    ▀\    ▀\ ▀\       ▀\ ▀\ ▀\    ▀\    ▀\ ▀\       ▀\    ▀\    ▀\    ▀\    ▀\ ▀\    ▀" "\\",
    r"▀\    ▀\ ▀\▀\▀\▀\     ▀\        ▀ ▀\▀\▀\ ▀\    ▀\    ▀\    ▀\▀\▀\▀\ ▀\▀\▀\   ▀\ ▀\ ▀\    ▀\    ▀\ ▀\       ▀ ▀\▀\▀\    ▀\    ▀\    ▀\ ▀\▀\▀" "\\",
    r"▀\    ▀\ ▀\  ▀\      ▀\         ▀\    ▀\ ▀\    ▀\    ▀\    ▀\    ▀\ ▀\       ▀\ ▀\ ▀\    ▀\    ▀\ ▀\       ▀\    ▀\    ▀\    ▀\    ▀\ ▀\  ▀\  ",
    r"▀\    ▀\ ▀\   ▀\   ▀\           ▀\    ▀\ ▀\    ▀\    ▀\    ▀\    ▀\ ▀\       ▀\ ▀\ ▀\    ▀\    ▀  ▀\       ▀\    ▀\    ▀\    ▀\    ▀\ ▀\   ▀\ ",
    r"▀\▀\▀\▀\ ▀\    ▀\ ▀\▀\▀\▀\      ▀\    ▀\ ▀\▀\▀\▀\    ▀\    ▀\    ▀\ ▀\▀\▀\▀\ ▀\  ▀\▀\    ▀\    ▀\ ▀\▀\▀\▀\ ▀\    ▀\    ▀\    ▀\▀\▀\▀\ ▀\    ▀\ ",
]

# Minimum console width needed to render the big banner without wrapping
BANNER_BIG_MIN_WIDTH = 135


def _gradient_color(pos: float, phase: float) -> str:
    """Return a hex color for position `pos` (0..1) shifted by `phase` (0..1)."""
    n = len(PASTEL_CYCLE)
    idx = (pos * n + phase * n) % n
    i0 = int(idx) % n
    i1 = (i0 + 1) % n
    frac = idx - int(idx)
    return _lerp_hex(PASTEL_CYCLE[i0], PASTEL_CYCLE[i1], frac)


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02X}{g:02X}{b:02X}"


def render_banner(phase: float = 0.0, width: Optional[int] = None) -> Text:
    """Render the DRZ AUTHENTICATOR banner with a sweeping pastel gradient.

    `phase` shifts the gradient horizontally to animate. Returns a Rich Text.
    `width`: console width; picks big block art when wide enough, else small.
    """
    if width is None:
        width = Console().size.width
    art = BANNER_ART_BIG if width >= BANNER_BIG_MIN_WIDTH else BANNER_ART_SMALL
    text = Text()
    max_len = max(len(line) for line in art)
    for row_i, line in enumerate(art):
        for col_i, ch in enumerate(line):
            if ch == " ":
                text.append(" ")
                continue
            pos = (col_i / max_len + row_i * 0.04) % 1.0
            color = _gradient_color(pos, phase)
            text.append(ch, style=f"bold {color}")
        if row_i != len(art) - 1:
            text.append("\n")
    return text
