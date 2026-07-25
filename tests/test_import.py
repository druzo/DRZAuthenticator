import pytest
from unittest.mock import patch, Mock
from totp_app import TOTPApp


def test_import_key_method_exists():
    """Verify import screen can be imported."""
    from screens.import_key import ImportScreen
    assert ImportScreen is not None


def test_storage_accessible():
    """Verify storage is accessible from app."""
    app = TOTPApp()
    assert hasattr(app, 'storage')
    assert hasattr(app.storage, 'get_keys')
    assert hasattr(app.storage, 'add_key')
    assert hasattr(app.storage, 'remove_key')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
