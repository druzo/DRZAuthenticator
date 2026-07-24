import time
import json
import os
import sys
import select
import termios
import pyperclip
import threading
import pyotp
import readchar
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich.align import Align
from rich.box import ROUNDED
from rich.live import Live
from rich.text import Text
from rich import print
from totp_encrypted_storage import TOTPEncryptedStorage
from ui_theme import (
    PALETTE, make_console, render_banner_panel, styled_panel, arrow_menu,
)
from version import __version__

class TOTPApp:
    """Main TOTP application class with CLI interface."""
    
    def __init__(self, password: str = None):
        self.storage = TOTPEncryptedStorage()
        # Store password for caching (not read from key.env anymore)
        self._password = password
        self.console = make_console()
        self.running = True
        self.language = "en"  # Default language
        self.translations = {}
        self.load_language(self.language)

    def clear_screen(self):
        """Clear the terminal screen."""
        self.console.clear()
    
    def print_centered(self, text):
        """Print text aligned to the center of the screen."""
        self.console.print(Align.center(text))
        
    def ask_centered(self, prompt_text, **kwargs):
        """Display a centered prompt and retrieve user input centered on the screen."""
        self.print_centered(prompt_text)
        terminal_width = self.console.width
        prompt_prefix = " > "
        padding_len = max(0, (terminal_width // 2) - len(prompt_prefix))
        padding = " " * padding_len
        return Prompt.ask(f"{padding}{prompt_prefix}", **kwargs)
        
    def wait_for_enter(self):
        """Prompt the user to press Enter to continue, centered on the screen."""
        terminal_width = self.console.width
        prompt_str = "Press Enter to continue..."
        padding_len = max(0, (terminal_width // 2) - (len(prompt_str) // 2))
        padding = " " * padding_len
        try:
            input(f"\n{padding}{prompt_str}")
        except (KeyboardInterrupt, EOFError):
            pass
    
    def print_banner(self, phase: float = 0.0):
        """Print the animated pastel-gradient DRZ AUTHENTICATOR banner."""
        panel = render_banner_panel(phase)
        self.console.print(Align.center(panel))

    def menu_items(self):
        """Build the (key, label) list for the main menu."""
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
    
    def load_language(self, lang_code):
        """Load translation file for specified language."""
        try:
            with open(f"src/lang_{lang_code}.json", 'r', encoding='utf-8') as f:
                self.translations = json.load(f)
        except FileNotFoundError:
            # Fallback to English if requested language file not found
            print(f"[yellow]Translation file for {lang_code} not found, falling back to English[/yellow]")
            with open("src/lang_en.json", 'r', encoding='utf-8') as f:
                self.translations = json.load(f)
    
    def get_text(self, key):
        """Get translated text for a given key."""
        return self.translations.get(key, key)  # fallback to key if not found
    
    def set_language(self, lang_code):
        """Set the current language and reload translations."""
        self.language = lang_code
        # Avoid calling load_language during tests to prevent extra calls
        if hasattr(self, 'test_mode') and self.test_mode:
            return
        self.load_language(lang_code)
    
    def display_menu(self):
        """Display the main menu via animated arrow-key navigation. Returns chosen key or None."""
        self.clear_screen()
        items = self.menu_items()
        nav_hint = self.get_text("nav_hint")
        idx = arrow_menu(
            self.console,
            title=self.get_text("menu_title"),
            items=items,
            nav_hint=nav_hint,
            version=__version__,
        )
        if idx < 0:
            return "0"  # back/quit => exit
        return items[idx][0]
    
    FIELD_WIDTH = 32

    def _render_field(self, text, pos, focused, blink_on, masked=False):
        """Render one input field: fixed-width box, bg color, blinking block cursor."""
        bg = PALETTE["panel_dim"]
        fg = PALETTE["peach"] if focused else PALETTE["text_dim"]
        base = f"{fg} on {bg}"
        display = "*" * len(text) if masked else text
        pos = max(0, min(pos, len(display)))
        cells = list(display)
        if focused:
            cells.insert(pos, "\0")  # cursor placeholder
        t = Text()
        for ch in cells:
            if ch == "\0":
                if blink_on:
                    t.append(" ", style=f"on {PALETTE['peach']}")
                else:
                    t.append(" ", style=f"on {bg}")
            else:
                t.append(ch, style=base)
        t.append(" " * max(0, self.FIELD_WIDTH - len(cells)), style=f"on {bg}")
        return t

    def _build_add_key_frame(self, keys, fields, focus, phase, blink_on, message=None) -> Group:
        """Build a single frame for the add key screen: banner + key list + form + hint."""
        banner = render_banner_panel(phase)

        header = Text(self.get_text("status_add_key"), style=f"bold {PALETTE['sky']}")

        # Show list of all keys (reusing key table builder)
        key_table = self._build_key_table(keys)

        # Build form panel
        form_panel = styled_panel("")
        form_table = Table(show_header=False, box=None, padding=(0, 2), expand=False)
        form_table.add_column("cursor", style=PALETTE["rose"], width=2)
        form_table.add_column("label", style=PALETTE["lavender"], width=12)
        form_table.add_column("value", min_width=self.FIELD_WIDTH)

        # Name input row
        name_label = Text(self.get_text("prompt_key_name"), style=PALETTE["lavender"])
        name_value = self._render_field(fields[0]["value"], fields[0]["pos"], focus == 0, blink_on)
        form_table.add_row(
            Text("❯" if focus == 0 else " ", style=f"bold {PALETTE['rose']}"),
            name_label, name_value,
        )

        # Secret input row (masked)
        secret_label = Text(self.get_text("prompt_secret"), style=PALETTE["lavender"])
        secret_value = self._render_field(fields[1]["value"], fields[1]["pos"], focus == 1, blink_on, masked=True)
        form_table.add_row(
            Text("❯" if focus == 1 else " ", style=f"bold {PALETTE['rose']}"),
            secret_label, secret_value,
        )

        # Submit button row
        button_label = Text(f"[ {self.get_text('add_key_button')} ]", style=f"bold {PALETTE['mint']} on {PALETTE['panel_dim']}" if focus == 2 else PALETTE["mint"])
        form_table.add_row(
            Text("❯" if focus == 2 else " ", style=f"bold {PALETTE['rose']}"),
            "", button_label,
        )

        # Add message if provided
        if message:
            form_table.add_row("", "", Text.from_markup(message))

        form_panel.renderable = form_table

        hint = Text(self.get_text("form_nav_hint"), style=f"italic {PALETTE['text_dim']}")

        elements = [
            Align.center(banner),
            Align.center(header),
            Align.center(key_table),
            Align.center(form_panel),
            Align.center(hint),
        ]

        return Group(*elements)
    
    def _submit_add_key(self, name, secret):
        """Helper to submit add key form. Returns (success: bool, message: str)."""
        if not name.strip():
            return False, self.get_text("error_empty_name")
            
        if not secret.strip():
            return False, self.get_text("error_empty_secret")
            
        # Validate secret
        if not self.storage.validate_secret(secret):
            return False, self.get_text("error_invalid_secret")

        # Add to storage
        success = self.storage.add_key(name, secret)
        if success:
            return True, f"[ok]Successfully added key: {name}[/ok]"
        else:
            return False, self.get_text("error_duplicate_key").format(name=name)

    ESCAPE_SEQS = {
        "\x1b[A": "UP",
        "\x1b[B": "DOWN",
        "\x1b[C": "RIGHT",
        "\x1b[D": "LEFT",
        "\x1b[H": "HOME",
        "\x1b[F": "END",
        "\x1bOH": "HOME",
        "\x1bOF": "END",
        "\x1b[Z": "SHIFT_TAB",
        "\x1b[3~": "DELETE",
    }

    def _read_form_key(self):
        """Read one keypress for the form.

        readchar.readkey() blocks on a bare ESC (waits for an escape-sequence
        continuation) and raises KeyboardInterrupt on Ctrl+C. This reader:
        - returns a bare ESC after a 50ms grace period with no continuation
        - disables ISIG so Ctrl+C arrives as the byte '\\x03' (used for copy)
        - maps common escape sequences to readchar.key constants
        """
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        term = termios.tcgetattr(fd)
        try:
            term[3] &= ~(termios.ICANON | termios.ECHO | termios.ISIG)
            termios.tcsetattr(fd, termios.TCSAFLUSH, term)
            ch = os.read(fd, 1).decode(errors="ignore")
            if ch != "\x1b":
                return ch
            seq = ch
            while len(seq) < 6:
                ready, _, _ = select.select([fd], [], [], 0.05)
                if not ready:
                    break
                seq += os.read(fd, 8).decode(errors="ignore")
                if seq[-1:].isalpha() or seq[-1:] == "~":
                    break
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

        if seq == "\x1b":
            return readchar.key.ESC
        mapped = self.ESCAPE_SEQS.get(seq)
        if mapped:
            return getattr(readchar.key, mapped)
        return seq

    def _add_key_form(self):
        """Interactive form for adding a new key."""
        keys = self.storage.get_keys()
        fields = [{"value": "", "pos": 0}, {"value": "", "pos": 0}]  # name, secret
        focus = 0  # 0=name field, 1=secret field, 2=button
        message = None
        blink_on = True

        self.console.show_cursor(False)
        phase = 0.0
        update_lock = threading.Lock()

        try:
            with Live(
                self._build_add_key_frame(keys, fields, focus, phase, blink_on, message),
                console=self.console,
                refresh_per_second=4,
                transient=True,
                screen=True
            ) as live:
                stop_event = threading.Event()

                def safe_update():
                    with update_lock:
                        live.update(self._build_add_key_frame(keys, fields, focus, phase, blink_on, message))

                def tick():
                    nonlocal phase, blink_on
                    tick_count = 0
                    while not stop_event.is_set():
                        phase = (phase + 0.08) % 1.0
                        tick_count += 1
                        if tick_count % 2 == 0:
                            blink_on = not blink_on
                        safe_update()
                        stop_event.wait(0.25)

                timer = threading.Thread(target=tick, daemon=True)
                timer.start()

                while True:
                    key = self._read_form_key()

                    if key == readchar.key.ESC:
                        stop_event.set()
                        return
                    elif key == readchar.key.TAB:  # Forward tab
                        focus = (focus + 1) % 3
                        safe_update()
                    elif key == readchar.key.SHIFT_TAB:  # Backward tab
                        focus = (focus - 1) % 3
                        safe_update()
                    elif key == readchar.key.UP:
                        focus = (focus - 1) % 3
                        safe_update()
                    elif key == readchar.key.DOWN:
                        focus = (focus + 1) % 3
                        safe_update()
                    elif key == readchar.key.ENTER:
                        if focus == 2:  # Submit button selected
                            success, msg = self._submit_add_key(fields[0]["value"], fields[1]["value"])
                            message = msg
                            if success:
                                fields = [{"value": "", "pos": 0}, {"value": "", "pos": 0}]
                                keys = self.storage.get_keys()  # Refresh key list
                            safe_update()
                        else:
                            focus = (focus + 1) % 3
                            safe_update()
                    elif focus in (0, 1):  # Editing keys only apply to text fields
                        field = fields[focus]
                        if key in (readchar.key.BACKSPACE, "\x08"):
                            if field["pos"] > 0:
                                field["value"] = field["value"][:field["pos"] - 1] + field["value"][field["pos"]:]
                                field["pos"] -= 1
                            message = None
                            safe_update()
                        elif key in (readchar.key.DELETE, readchar.key.SUPR):
                            if field["pos"] < len(field["value"]):
                                field["value"] = field["value"][:field["pos"]] + field["value"][field["pos"] + 1:]
                            message = None
                            safe_update()
                        elif key == readchar.key.LEFT:
                            field["pos"] = max(0, field["pos"] - 1)
                            safe_update()
                        elif key == readchar.key.RIGHT:
                            field["pos"] = min(len(field["value"]), field["pos"] + 1)
                            safe_update()
                        elif key == readchar.key.HOME:
                            field["pos"] = 0
                            safe_update()
                        elif key == readchar.key.END:
                            field["pos"] = len(field["value"])
                            safe_update()
                        elif key == readchar.key.CTRL_V:  # Paste from clipboard
                            try:
                                clip = pyperclip.paste().replace("\r", "").replace("\n", "")
                                if clip:
                                    field["value"] = field["value"][:field["pos"]] + clip + field["value"][field["pos"]:]
                                    field["pos"] += len(clip)
                                    message = None
                            except Exception:
                                pass
                            safe_update()
                        elif key == readchar.key.CTRL_C:  # Copy field value to clipboard
                            try:
                                pyperclip.copy(field["value"])
                                message = f"[ok]{self.get_text('password_copied_hint')}[/ok]"
                            except Exception:
                                pass
                            safe_update()
                        else:  # Printable characters — insert at cursor
                            try:
                                if len(key) == 1 and key.isprintable():
                                    field["value"] = field["value"][:field["pos"]] + key + field["value"][field["pos"]:]
                                    field["pos"] += 1
                                    message = None
                                    safe_update()
                            except Exception:
                                pass

        except KeyboardInterrupt:
            pass
        finally:
            self.console.show_cursor(True)

    def add_key(self):
        """Add a new authentication key."""
        self._add_key_form()
    
    def _build_password_frame(self, keys, phase: float = 0.0, selected_index: int = None, copied_time: float = None) -> Group:
        """Build a single frame: banner + password table."""
        banner = render_banner_panel(phase)

        table = Table(
            title=self.get_text("table_header_name"),
            show_header=True,
            header_style=f"bold {PALETTE['lavender']}",
            border_style=PALETTE["border"],
            box=ROUNDED,
            style=f"on {PALETTE['panel']}",
        )
        table.add_column("#", style=PALETTE["text_dim"], width=3)
        table.add_column(self.get_text("table_header_name"), style=PALETTE["sky"])
        table.add_column(self.get_text("table_header_password"), style=f"bold {PALETTE['mint']}")
        table.add_column(self.get_text("table_header_expires"), style=PALETTE["lavender"])
        table.add_column(self.get_text("table_header_status"), style=PALETTE["peach"])

        for i, key in enumerate(keys, 1):
            try:
                totp = pyotp.TOTP(key['secret'])
                password = totp.now()
                remaining = 30 - (int(time.time()) % 30)
                bar_len = 16
                filled = int(bar_len * remaining / 30)
                bar = "[" + "█" * filled + "░" * (bar_len - filled) + f"] {remaining:02d}s"
                status = self.get_text("table_cell_valid") if remaining > 0 else self.get_text("table_cell_expired")
                
                # Highlight selected row (selected_index is 0-indexed)
                if selected_index is not None and (i - 1) == selected_index:
                    row_style = f"bold {PALETTE['peach']}"
                    table.add_row(str(i), key['name'], password, bar, status, style=row_style)
                else:
                    table.add_row(str(i), key['name'], password, bar, status)
            except Exception as e:
                table.add_row(str(i), key['name'], "[err]Error[/err]", "N/A", f"[err]{str(e)}[/err]")

        header = Text(self.get_text("status_show_passwords_dynamic"), style=f"bold {PALETTE['sky']}")
        hint = self._build_password_hint(copied_time)
        
        elements = [
            Align.center(banner),
            Align.center(header),
            Align.center(table),
            Align.center(hint),
        ]

        return Group(*elements)
    
    def _build_password_hint(self, copied_time: float = None) -> Text:
        """Build hint text with optional copied feedback."""
        if copied_time and time.time() - copied_time < 2.0:
            # Show "Copied!" for ~2 seconds after copy
            return Text(self.get_text("password_copied_hint"), style=f"bold {PALETTE['mint']}")
        else:
            return Text(self.get_text("password_select_hint"), style=f"italic {PALETTE['text_dim']}")

    def _build_key_table(self, keys, selected_index: int = None) -> Table:
        """Build a reusable key-list table matching the password table style."""
        table = Table(
            title=self.get_text("table_header_name"),
            show_header=True,
            header_style=f"bold {PALETTE['lavender']}",
            border_style=PALETTE["border"],
            box=ROUNDED,
            style=f"on {PALETTE['panel']}",
        )
        table.add_column("#", style=PALETTE["text_dim"], width=3)
        table.add_column(self.get_text("table_header_name"), style=PALETTE["sky"])
        table.add_column(self.get_text("table_header_created"), style=PALETTE["mint"])

        for i, key in enumerate(keys):
            created = key.get('created_at', 'Unknown')
            if selected_index is not None and i == selected_index:
                table.add_row(str(i + 1), key['name'], created, style=f"bold {PALETTE['peach']}")
            else:
                table.add_row(str(i + 1), key['name'], created)

        return table

    def _build_key_list_frame(self, keys, phase: float = 0.0, selected_index: int = None, status_key: str = "status_list_keys", hint: str = None) -> Group:
        """Build a single frame: banner + key-list table."""
        banner = render_banner_panel(phase)
        header = Text(self.get_text(status_key), style=f"bold {PALETTE['sky']}")
        table = self._build_key_table(keys, selected_index)
        if hint is None:
            hint = self.get_text("password_select_hint")
        hint_text = Text(hint, style=f"italic {PALETTE['text_dim']}")
        return Group(
            Align.center(banner),
            Align.center(header),
            Align.center(table),
            Align.center(hint_text),
        )

    def _build_help_frame(self, phase: float = 0.0) -> Group:
        """Build a single frame: banner + header + help panel + hint."""
        banner = render_banner_panel(phase)
        header = Text(self.get_text("status_help"), style=f"bold {PALETTE['sky']}")
        content = styled_panel(self.get_text("help_text"))
        hint = Text(self.get_text("nav_hint"), style=f"italic {PALETTE['text_dim']}")
        return Group(
            Align.center(banner),
            Align.center(header),
            Align.center(content),
            Align.center(hint),
        )

    def show_passwords(self):
        """Display all passwords with live updates (no blink)."""
        keys = self.storage.get_keys()
        if not keys:
            self.print_centered(f"[warn]{self.get_text('error_no_keys_found')}[/warn]")
            time.sleep(2)
            return

        self.console.show_cursor(False)
        phase = 0.0
        selected_index = 0
        copied_time = None
        update_lock = threading.Lock()

        frame = self._build_password_frame(keys, phase, selected_index, copied_time)

        try:
            with Live(frame, console=self.console, refresh_per_second=4, transient=True, screen=True) as live:
                stop_event = threading.Event()

                def safe_update():
                    with update_lock:
                        live.update(self._build_password_frame(keys, phase, selected_index, copied_time))

                def tick():
                    nonlocal phase, copied_time
                    while not stop_event.is_set():
                        phase = (phase + 0.08) % 1.0
                        safe_update()
                        stop_event.wait(0.25)

                timer = threading.Thread(target=tick, daemon=True)
                timer.start()

                while True:
                    key = readchar.readkey()

                    if key in ("q", "Q", readchar.key.ESC, readchar.key.CTRL_C):
                        stop_event.set()
                        break
                    elif key in (readchar.key.UP, "k"):
                        selected_index = (selected_index - 1) % len(keys)
                        safe_update()
                    elif key in (readchar.key.DOWN, "j"):
                        selected_index = (selected_index + 1) % len(keys)
                        safe_update()
                    elif key in (readchar.key.ENTER, readchar.key.RIGHT, "l"):
                        try:
                            secret = keys[selected_index]['secret']
                            totp = pyotp.TOTP(secret)
                            password = totp.now()
                            pyperclip.copy(password)
                            copied_time = time.time()
                            safe_update()
                        except Exception:
                            pass

        except KeyboardInterrupt:
            pass
        finally:
            self.console.show_cursor(True)
    
    def list_keys(self):
        """List all stored keys with full-screen atomic render."""
        keys = self.storage.get_keys()
        if not keys:
            self.clear_screen()
            self.print_banner()
            self.print_centered(f"[warn]{self.get_text('error_no_keys_found')}[/warn]")
            time.sleep(2)
            return

        self.console.show_cursor(False)
        phase = 0.0
        hint = self.get_text("nav_hint")
        frame = self._build_key_list_frame(keys, phase, hint=hint)

        try:
            with Live(frame, console=self.console, refresh_per_second=4, transient=True, screen=True) as live:
                stop_event = threading.Event()

                def tick():
                    nonlocal phase
                    while not stop_event.is_set():
                        phase = (phase + 0.08) % 1.0
                        live.update(self._build_key_list_frame(keys, phase, hint=hint))
                        stop_event.wait(0.25)

                timer = threading.Thread(target=tick, daemon=True)
                timer.start()

                while True:
                    key = readchar.readkey()
                    if key in (readchar.key.ENTER, "q", "Q", readchar.key.ESC, readchar.key.CTRL_C):
                        stop_event.set()
                        break
        except KeyboardInterrupt:
            pass
        finally:
            self.console.show_cursor(True)
    
    def remove_key(self):
        """Remove an existing key via arrow-key selection."""
        keys = self.storage.get_keys()
        if not keys:
            self.clear_screen()
            self.print_banner()
            self.print_centered(f"[warn]{self.get_text('error_no_keys_found')}[/warn]")
            time.sleep(2)
            return

        self.console.show_cursor(False)
        phase = 0.0
        selected_index = 0
        update_lock = threading.Lock()
        hint = self.get_text("prompt_remove_key")

        try:
            with Live(
                self._build_key_list_frame(keys, phase, selected_index, "status_remove_key", hint),
                console=self.console, refresh_per_second=4, transient=True, screen=True,
            ) as live:
                stop_event = threading.Event()

                def safe_update():
                    with update_lock:
                        live.update(self._build_key_list_frame(keys, phase, selected_index, "status_remove_key", hint))

                def tick():
                    nonlocal phase
                    while not stop_event.is_set():
                        phase = (phase + 0.08) % 1.0
                        safe_update()
                        stop_event.wait(0.25)

                timer = threading.Thread(target=tick, daemon=True)
                timer.start()

                while True:
                    key = readchar.readkey()

                    if key in ("q", "Q", readchar.key.ESC, readchar.key.CTRL_C):
                        stop_event.set()
                        return
                    elif key in (readchar.key.UP, "k"):
                        selected_index = (selected_index - 1) % len(keys)
                        safe_update()
                    elif key in (readchar.key.DOWN, "j"):
                        selected_index = (selected_index + 1) % len(keys)
                        safe_update()
                    elif key in (readchar.key.ENTER, readchar.key.RIGHT, "l"):
                        stop_event.set()
                        break
        except KeyboardInterrupt:
            return
        finally:
            self.console.show_cursor(True)

        # Confirm removal
        self.clear_screen()
        self.print_banner()
        name = keys[selected_index]['name']
        self.print_centered(f"[warn]{self.get_text('prompt_remove_key')}:[/warn] [bold]{name}[/bold]")
        print()
        confirm = self.ask_centered("[bold]Confirm? (y/n)[/bold]", default="n")
        if confirm.lower() in ("y", "yes"):
            if self.storage.remove_key(name):
                self.print_centered(f"[ok]Successfully removed key: {name}[/ok]")
            else:
                self.print_centered(f"[err]{self.get_text('error_key_not_found').format(name=name)}[/err]")
        else:
            self.print_centered("[warn]Cancelled.[/warn]")
        time.sleep(2)
    
    def show_help(self):
        """Display help information with full-screen atomic render."""
        self.console.show_cursor(False)
        phase = 0.0
        frame = self._build_help_frame(phase)

        try:
            with Live(frame, console=self.console, refresh_per_second=4, transient=True, screen=True) as live:
                stop_event = threading.Event()

                def tick():
                    nonlocal phase
                    while not stop_event.is_set():
                        phase = (phase + 0.08) % 1.0
                        live.update(self._build_help_frame(phase))
                        stop_event.wait(0.25)

                timer = threading.Thread(target=tick, daemon=True)
                timer.start()

                while True:
                    key = readchar.readkey()
                    if key in (readchar.key.ENTER, "q", "Q", readchar.key.ESC, readchar.key.CTRL_C):
                        stop_event.set()
                        break
        except KeyboardInterrupt:
            pass
        finally:
            self.console.show_cursor(True)
    
    def import_key(self):
        """Import a key from an otpauth URI or QR code image."""
        try:
            from pyotp import parse_uri
            # Ask for URL or paste URI  
            uri = self.ask_centered("Paste OTP URI (otpauth://) or press Enter to scan QR code")
            
            if not uri.strip():
                # Try to read QR code from image
                try:
                    from pyzbar import pyzbar
                    import cv2
                    
                    # Prompt for image file    
                    img_path = self.ask_centered("Enter image path containing QR code (or press Enter to skip)")
                    
                    if img_path.strip():
                        # Read image
                        image = cv2.imread(img_path)
                        decoded_objects = pyzbar.decode(image)
                        
                        if not decoded_objects:
                            self.print_centered("[err]No QR Code found in image[/err]")
                            return
                        
                        uri = decoded_objects[0].data.decode('utf-8')
                        self.print_centered(f"[ok]URI extracted from QR code: {uri}[/ok]")
                        
                except Exception as e:
                    # Not critical - just print error and prompt for URI
                    print(f"Error reading QR image: {e}")
            
            if not uri.strip():
                self.print_centered("[err]No URI provided or scanned. Operation cancelled.[/err]")
                return
    
            # Parse URI using pyotp            
            totp = parse_uri(uri)
            
            # Extract key components
            name = totp.name
            secret = totp.secret 
            issuer = totp.issuer
            
            self.print_centered(f"[ok]Importing: {name}[/ok]")
            self.print_centered(f"[label]Secret:[/label] [value]{secret}[/value]")
            
            # If name was not provided in URI, suggest one
            if not name:
                name = self.ask_centered("Enter key name (or press Enter to use secret):")
                if not name.strip():
                    name = secret[:8]
            
            # Add to storage  
            success = self.storage.add_key(name, secret)
            if success:
                self.print_centered(f"[ok]Successfully imported '{name}'[/ok]")
            else:
                self.print_centered("[err]Failed to import (may already exist)![/err]")
        
        except ImportError:
            # pyotp not installed - fallback
            self.print_centered("[err]pyotp required for URI parsing. Please install first.[/err]") 
            return
        except Exception as e:
            self.print_centered(f"[err]Import failed: {e}[/err]")
    
    def handle_language_selection(self):
        """Handle language selection via arrow-key menu."""
        items = [
            ("1", "English"),
            ("2", "Português"),
            ("3", "Español"),
            ("0", self.get_text("menu_option_0")),
        ]
        nav_hint = self.get_text("nav_hint")
        idx = arrow_menu(
            self.console,
            title="Select Language / Idioma / Idioma",
            items=items,
            nav_hint=nav_hint,
        )
        if idx < 0:
            return
        choice = items[idx][0]
        
        if choice == "1":
            self.set_language("en")
            self.print_centered("[ok]Language changed to English[/ok]")
            time.sleep(1)
        elif choice == "2":
            self.set_language("pt")
            self.print_centered("[ok]Idioma alterado para Português[/ok]")
            time.sleep(1)
        elif choice == "3":
            self.set_language("es")
            self.print_centered("[ok]Idioma cambiado a Español[/ok]")
            time.sleep(1)
    
    def run(self):
        """Main application loop."""
        while self.running:
            choice = self.display_menu()
            print()
            
            if choice == "1":
                self.add_key()
            elif choice == "2":
                self.show_passwords()
            elif choice == "3":
                self.list_keys()
            elif choice == "4":
                self.remove_key()
            elif choice == "5":
                self.show_help()
            elif choice == "6":
                self.handle_language_selection()
            elif choice == "7":
                self.import_key()
            elif choice == "0":
                self.print_centered(self.get_text("message_goodbye"))
                self.running = False
            else:
                self.print_centered(self.get_text("error_invalid_option"))
                time.sleep(2)