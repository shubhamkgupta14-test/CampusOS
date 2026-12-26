from app.core.config import get_settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_round_trip() -> None:
    encoded = hash_password("StrongPassword123!")
    assert encoded != "StrongPassword123!"
    assert verify_password("StrongPassword123!", encoded)
    assert not verify_password("wrong-password", encoded)


def test_access_token_contains_tenant_claim(monkeypatch) -> None:
    get_settings.cache_clear()
    token = create_access_token(user_id="user-id", role="GLOBAL_ADMIN", school_id="school-id")
    claims = decode_access_token(token)
    assert claims["school_id"] == "school-id"
    assert claims["role"] == "GLOBAL_ADMIN"
