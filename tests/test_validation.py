import pytest
from totp_encrypted_storage import TOTPEncryptedStorage

def test_validate_secret_valid():
    """Test that valid base32 secrets are accepted."""
    storage = TOTPEncryptedStorage()
    
    # Valid TOTP secrets (base32 encoded)
    valid_secrets = [
        "JBSWY3DPEHPK3PXP",  # Google Authenticator default
        "AAAAAA",            # Simple valid secret  
    ]
    
    for secret in valid_secrets:
        assert storage.validate_secret(secret) == True

def test_validate_secret_invalid():
    """Test that invalid secrets are rejected."""
    storage = TOTPEncryptedStorage()
    
    # These should be false
    invalid_secrets = [
        "",                  # Empty
        "ABCD!",             # Invalid character  
    ]
    
    for secret in invalid_secrets:
        assert storage.validate_secret(secret) == False

def test_validate_secret_whitespace():
    """Test that whitespace is handled correctly."""
    storage = TOTPEncryptedStorage()
    
    # Valid with spaces - should strip and validate
    valid_with_spaces = [
        "JBS WY3DPEHPK3PXP",
        " ABCDEFGHIJKLMNOPQRSTUVWXYZ234567 ",
    ]
    
    for secret in valid_with_spaces:
        assert storage.validate_secret(secret) == True

def test_update_key_uri():
    """Test that update_key_uri sets the URI on an existing key."""
    storage = TOTPEncryptedStorage()
    # Mock load/save to avoid file I/O
    storage.load_keys = lambda: [
        {"name": "test", "secret": "JBSWY3DPEHPK3PXP", "key_uri": ""}
    ]
    saved = []
    storage.save_keys = lambda keys: (saved.clear() or saved.extend(keys)) or True

    result = storage.update_key_uri("test", "https://example.com")
    assert result is True
    assert saved[0]["key_uri"] == "https://example.com"

def test_update_key_uri_not_found():
    """Test that update_key_uri returns False for unknown key."""
    storage = TOTPEncryptedStorage()
    storage.load_keys = lambda: [
        {"name": "test", "secret": "JBSWY3DPEHPK3PXP", "key_uri": ""}
    ]

    result = storage.update_key_uri("nonexistent", "https://example.com")
    assert result is False

if __name__ == "__main__":
    pytest.main([__file__, "-v"])