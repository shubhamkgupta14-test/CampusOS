from app.core.config import Settings


def settings_for(environment: str) -> Settings:
    return Settings(
        app_env=environment,
        database_url="postgresql+asyncpg://user:password@database/campusos",
        redis_url="redis://cache/0",
        jwt_secret="this-is-a-test-secret-with-enough-length",
        root_email="root@example.com",
        root_password="SafePassword123!",
        dev_fixed_password_enabled=True,
        dev_fixed_password="CampusOS123!",
        dev_auto_prefill_password=True,
        mfa_enabled=False,
        mfa_required_for_root=False,
        force_first_login_password_set=False,
        show_root_login_link_on_school_login=True,
    )


def test_development_keeps_explicit_convenience_flags() -> None:
    settings = settings_for("development")
    assert settings.dev_fixed_password_enabled is True
    assert settings.show_root_login_link_on_school_login is True


def test_production_forces_strict_security_flags() -> None:
    settings = settings_for("production")
    assert settings.dev_fixed_password_enabled is False
    assert settings.dev_auto_prefill_password is False
    assert settings.mfa_enabled is True
    assert settings.mfa_required_for_root is True
    assert settings.force_first_login_password_set is True
    assert settings.show_root_login_link_on_school_login is False


def test_test_environment_forces_strict_security_flags() -> None:
    settings = settings_for("test")
    assert settings.dev_fixed_password_enabled is False
    assert settings.dev_auto_prefill_password is False
    assert settings.mfa_enabled is True
    assert settings.mfa_required_for_root is True
    assert settings.force_first_login_password_set is True
    assert settings.show_root_login_link_on_school_login is False


def test_document_upload_limit_is_capped_at_two_mb():
    settings = settings_for("development")
    assert settings.document_upload_max_mb == 2
    updated = Settings(**{**settings.model_dump(), "document_upload_max_mb": 10})
    assert updated.document_upload_max_mb == 2
