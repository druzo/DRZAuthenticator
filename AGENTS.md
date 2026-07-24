# AGENTS.md

## Project Overview

DRZAuthenticator: TOTP (Time-based One-Time Password) authenticator with Textual TUI.
Stores encrypted TOTP secrets, shows live-updating codes with site favicons,
copies codes to clipboard, supports en/pt/es languages.

- **Version**: `src/version.py` (`__version__ = "0.03"`)
- **Upstream**: https://github.com/druzo/DRZAuthenticator
- **Commit messages**: written in Portuguese (follow existing git log style)

## Python Environment

- **Python**: 3.14.4, system-managed, PEP 668 externally-managed (direct pip install blocked)
- **Install deps**: `python3 -m pip install --user -r requirements.txt`
  (add `--break-system-packages` if `--user` also blocked)
- **Upgrade pip**: `python3 -m pip install --upgrade pip --break-system-packages`

### Broken venv warning

Repo root contains a venv (`bin/`, `lib/`, `lib64/`, `pyvenv.cfg`, `include/`) that is
**empty and unusable**: no pip module, zero site-packages. Some venv files are tracked
in git. Do NOT run `bin/python` — it lacks all dependencies. Always use system `python3`.
Do not delete tracked venv files unless user explicitly asks.

## Commands

- **Run app**: `python3 src/main.py`
- **Run tests**: `python3 -m pytest`
  - Config in `pyproject.toml [tool.pytest.ini_options]`: testpaths `tests/`,
    auto-generates `.coverage` + `htmlcov/` (both gitignored)
- **Setup script**: `setup.sh` is legacy/incomplete (installs only pyotp+rich) — use requirements.txt
- **End-user installer**: `install.sh` / `install.ps1` (clones tag to `~/.local/share/DRZAuthenticator`,
  creates `~/.local/bin/drz-authenticator` wrapper; supports install/update/uninstall)

## Dependencies

`requirements.txt` is source of truth:
`pyotp`, `rich`, `textual`, `pyperclip`, `requests`, `beautifulsoup4`, `pillow`, `textual-image`.

**Undeclared**: `cryptography` (Argon2id + Fernet, used by `src/encryption_utils.py`) —
currently arrives transitively. Add explicitly to requirements.txt if it ever goes missing.

`pyproject.toml` is **stale**: incomplete dependency list, wrong entry point (`main:main`),
version 0.1.0. Only its `[tool.pytest.ini_options]` section is actually used. Update it if
packaging becomes relevant, but prefer requirements.txt for deps.

## Project Structure

```
src/
  main.py                     # Entry point. Inserts src/ into sys.path, pre-imports
                              # screens.passwords to warm textual_image detection, runs TOTPApp
  totp_app.py                 # TOTPApp (textual.App). Config load/validate, i18n
                              # (get_text/set_language/load_language), ctrl+q binding
  totp_encrypted_storage.py   # TOTPEncryptedStorage: CRUD over encrypted src/totp_keys.json
                              # (add/rename/update_key_uri/remove), mtime-based decrypt cache
  encryption_utils.py         # Argon2id KDF (32B key, 3 iter, 64MB) + Fernet; 16B random
                              # salt prepended to ciphertext
  icon_fetcher.py             # Favicon fetch: requests+bs4 parse <link rel=icon>,
                              # fallback /favicon.ico, PIL convert RGBA PNG, disk cache
  ui_theme.py                 # PALETTE (pastel on dark #1E1E2E), Rich THEME, animated
                              # gradient ASCII banner (render_banner)
  version.py                  # __version__
  lang_en.json / lang_pt.json / lang_es.json   # i18n translation key-value files
  screens/
    main_menu.py              # Banner + OptionList menu
    passwords.py              # PasswordScreen: live TOTP list (0.25s tick), bg icon fetch
                              # threads, clipboard copy (3 retries), edit/delete actions;
                              # ConfirmDeleteScreen modal (y/s=yes, n/esc=no)
    password_row.py           # PasswordRow custom Widget (icon+name+code+bar+status,
                              # height 16), textual-image import with safety patches
    add_key.py                # Form: name + base32 secret + optional site URL
    edit_key.py               # Form: rename key + edit key_uri
    import_key.py             # Import from otpauth:// URI
    language.py               # Language picker (en/pt/es)
    help.py                   # Help text screen
tests/
  conftest.py                 # Inserts src/ into sys.path (flat imports for tests)
  test_app.py test_import.py test_language.py test_validation.py test_version.py
config.json                   # Local user config (gitignored). Keys: language, icon_render_mode
requirements.txt              # Dependency source of truth
install.sh / install.ps1      # End-user installers
setup.sh                      # Legacy dev setup (incomplete)
```

Data files (gitignored, never commit):
- `src/totp_keys.json` — encrypted key store (binary: salt + Fernet ciphertext)
- `config.json` — user preferences

## Architecture Notes

### Imports are flat, not packaged

`main.py` and `tests/conftest.py` put `src/` on `sys.path`. All imports are bare
(`from totp_encrypted_storage import ...`, `from screens.passwords import ...`).
Never use relative/package imports (`from src...` breaks).

### Config system

`config.json` read from **current working directory** (not script dir) — app must be
launched from repo root or config silently defaults. Validated against `_CONFIG_SCHEMA`
in `totp_app.py`:

| key | type | default | valid values |
|-----|------|---------|--------------|
| `language` | str | `en` | `en`, `pt`, `es` |
| `icon_render_mode` | str | `auto` | `auto`, `tgp`, `sixel`, `halfcell`, `unicode` |

Unknown/invalid values fall back to defaults. Add new config keys by extending
`_CONFIG_SCHEMA` (gives validation + defaults for free).

### i18n

- All UI strings MUST go through `app.get_text("key")` — never hardcode user-facing text
- Translation keys live in all 3 `src/lang_*.json` files; adding a key = add to all three
- Missing key renders the key itself as fallback; missing lang file falls back to English
- `set_language()` persists to config.json

### Storage & encryption

- Keys stored encrypted in `src/totp_keys.json` (path relative to storage module file)
- Encryption password is deterministic: sha256 of `name+secret+created_at` (see
  `_get_password`). No user master password currently
- Decrypted keys cached in memory, invalidated by file mtime — if you write the file
  outside `save_keys()`, cache may go stale
- Secret validation: base32 regex `^[A-Z2-7=]+$` + `pyotp.TOTP()` construction

### Screens & navigation

Standard Textual screen stack: `app.push_screen(...)`, `app.pop_screen()`,
modals via `push_screen(screen, callback)` + `dismiss(result)`.
Screen imports inside methods (lazy) to keep startup fast — follow that pattern.

### Icon pipeline

1. Cache: `~/.cache/drz_authenticator/icons/<sha256(uri)>.png` (delete dir to clear)
2. Cache hit (memory dict or disk) → render instantly
3. Miss → daemon thread downloads → `app.call_from_thread` → update all matching rows
4. Never do network I/O on the UI thread — follow `_maybe_fetch_icon` pattern

### Icon rendering

Uses `textual-image` (`Image` widget) for full-resolution icon display.
Render mode configurable via `icon_render_mode` in `config.json`:
`auto` (default) | `tgp` | `sixel` | `halfcell` | `unicode`.
Auto-detects terminal protocol: Kitty TGP → Sixel → halfcell fallback.
**Note**: terminals that answer the TGP probe but don't render it (Warp, Konsole, WezTerm)
need `"icon_render_mode": "halfcell"` or icons stay invisible.
Icons rendered at 16×16 cells in each password row via `PasswordRow` widget (custom row
widget, replaces DataTable).

`password_row.py` patches `textual_image._terminal.get_cell_size` at import time:
upstream crashes with ZeroDivisionError when terminal reports columns=0; patch falls
back to VT340 cell size (10×20). Keep patch when upgrading textual-image.

### Theme

All colors from `PALETTE` dict in `ui_theme.py` (pastel on `#1E1E2E`). Screen CSS is
built with f-strings referencing PALETTE — reuse it, don't invent new hex values.

## Conventions

- UI strings: `get_text()` key in all 3 lang files
- Colors: `PALETTE` keys only
- Screens: lazy imports inside action methods
- Network: background threads + `call_from_thread`
- Minimal changes; match existing code style (4-space indent, type hints on storage/utils)
- Commit messages in Portuguese, short imperative (see `git log`)
- Run `python3 -m pytest` before considering work done

## Gotchas

- `bin/python` venv is broken — always system `python3`
- `cryptography` not in requirements.txt but required at runtime
- `pyproject.toml` metadata stale — only pytest config section is live
- `config.json` resolved from CWD — run from repo root
- `.gitignore` contains broad `*.json` — new tracked JSON files need `git add -f`
- `src/totp_keys (Cópia).json` is an untracked local backup — ignore it, never commit
- `PasswordScreen` clipboard uses pyperclip; on headless Linux without xclip/xsel/wl-copy
  copy silently fails after 3 retries (by design)
