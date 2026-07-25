#!/usr/bin/env python3
"""
TOTP (Time-based One-Time Password) Application
A command-line tool for managing TOTP authentication keys and viewing dynamic passwords.
"""

import sys
import os

# When frozen by PyInstaller, bundled modules are extracted to sys._MEIPASS/src.
# When running from source, use the script directory.
if getattr(sys, 'frozen', False):
    _bundled_src = os.path.join(sys._MEIPASS, 'src')
    if _bundled_src not in sys.path:
        sys.path.insert(0, _bundled_src)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Pre-import to speed up entry to list screen:
# This warms up textual_image terminal capabilities before Textual starts,
# avoiding timeout waits on first navigation to PasswordScreen.
if getattr(sys, 'frozen', False):
    try:
        import textual_image._terminal
        textual_image._terminal.get_cell_size()
    except Exception:
        pass
try:
    import screens.passwords  # Pulls in icon_fetcher (requests/bs4/PIL), password_row, textual_image
except Exception:
    pass

from totp_app import TOTPApp


def main():
    """Main entry point for the TOTP application."""
    try:
        app = TOTPApp()
        app.run()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
