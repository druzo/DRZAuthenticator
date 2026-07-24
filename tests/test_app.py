import time
from unittest.mock import Mock, patch
from totp_app import TOTPApp


def test_init():
    """Test TOTPApp initialization."""
    app = TOTPApp()
    assert hasattr(app, 'storage')
    assert hasattr(app, 'language')
    assert app.language == "en"


def test_get_text():
    """Test text translation."""
    app = TOTPApp()
    app.translations = {"test_key": "translated_value"}

    result = app.get_text("test_key")
    assert result == "translated_value"

    # Test fallback behavior
    result = app.get_text("nonexistent")
    assert result == "nonexistent"


def test_menu_items():
    """Test menu items build correctly."""
    app = TOTPApp()
    items = app.menu_items()
    assert len(items) == 8
    assert items[0][0] == "1"
    assert items[-1][0] == "0"


@patch('totp_app.TOTPEncryptedStorage.add_key')
def test_submit_add_key_empty_name(mock_storage_add):
    """Test submitting key with empty name."""
    app = TOTPApp()
    success, _msg = app._submit_add_key("", "JBSWY3DPEHPK3PXP")

    assert success is False
    mock_storage_add.assert_not_called()


@patch('totp_app.TOTPEncryptedStorage.add_key')
def test_submit_add_key_empty_secret(mock_storage_add):
    """Test submitting key with empty secret."""
    app = TOTPApp()
    success, _msg = app._submit_add_key("test_name", "")

    assert success is False
    mock_storage_add.assert_not_called()


@patch('totp_app.TOTPEncryptedStorage.add_key', return_value=True)
@patch('totp_app.TOTPEncryptedStorage.validate_secret', return_value=True)
def test_submit_add_key_success(mock_validate, mock_add):
    """Test successful key submission."""
    app = TOTPApp()
    success, msg = app._submit_add_key("test_name", "JBSWY3DPEHPK3PXP")

    assert success is True
    assert "Successfully" in msg
    mock_add.assert_called_once()


@patch('totp_app.TOTPEncryptedStorage.add_key', return_value=False)
@patch('totp_app.TOTPEncryptedStorage.validate_secret', return_value=True)
def test_submit_add_key_duplicate(mock_validate, mock_add):
    """Test duplicate key submission."""
    app = TOTPApp()
    app.translations = {"error_duplicate_key": "Failed to add key: {name} (already exists)"}
    success, msg = app._submit_add_key("test_name", "JBSWY3DPEHPK3PXP")

    assert success is False
    assert "already exists" in msg


def test_banner_width_selection():
    """Big art picked for wide terminals, small for narrow."""
    from ui_theme import render_banner, BANNER_ART_BIG, BANNER_ART_SMALL
    wide = render_banner(0.0, width=200)
    narrow = render_banner(0.0, width=100)
    wide_lines = len(str(wide).split("\n"))
    narrow_lines = len(str(narrow).split("\n"))
    assert wide_lines == len(BANNER_ART_BIG)
    assert narrow_lines == len(BANNER_ART_SMALL)
