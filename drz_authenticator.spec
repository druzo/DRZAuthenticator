# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for DRZAuthenticator — single-file executable."""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_all

block_cipher = None

_src = os.path.join(os.path.dirname(os.path.abspath(SPEC)), 'src')

# Collect all textual_image files: pure Python, binaries, and data
_ti_all_datas, _ti_all_binaries, _ti_all_hiddenimports = collect_all('textual_image')

a = Analysis(
    [os.path.join(_src, 'main.py')],
    pathex=[_src],
    binaries=[
        *_ti_all_binaries,
    ],
    datas=[
        (os.path.join(_src, 'lang_en.json'), 'src'),
        (os.path.join(_src, 'lang_pt.json'), 'src'),
        (os.path.join(_src, 'lang_es.json'), 'src'),
        *_ti_all_datas,
    ],
    hiddenimports=[
        'screens.main_menu',
        'screens.passwords',
        'screens.password_row',
        'screens.add_key',
        'screens.edit_key',
        'screens.import_key',
        'screens.language',
        'screens.help',
        'totp_app',
        'totp_encrypted_storage',
        'encryption_utils',
        'icon_fetcher',
        'ui_theme',
        'version',
        'textual',
        'textual.widgets',
        'textual.containers',
        'textual.binding',
        'textual.css',
        'textual_image',
        'textual_image._terminal',
        'textual_image._tmux',
        'textual_image._posix',
        'textual_image._win32',
        'textual_image._geometry',
        'textual_image._pixeldata',
        'textual_image._sixel',
        'textual_image._utils',
        'textual_image.widget',
        'textual_image.widget._base',
        'textual_image.widget.sixel',
        'textual_image.renderable',
        'textual_image.renderable._protocol',
        'textual_image.renderable.halfcell',
        'textual_image.renderable.sixel',
        'textual_image.renderable.tgp',
        'textual_image.renderable.unicode',
        'cryptography',
        'cryptography.hazmat.primitives.kdf.argon2',
        'cryptography.hazmat.backends',
        'pyotp',
        'pyperclip',
        'requests',
        'bs4',
        'PIL',
        *_ti_all_hiddenimports,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='drz-authenticator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
