import pytest
from app.core.config import Settings
from app import main


@pytest.mark.asyncio
@pytest.mark.parametrize('environment', ['development','test','production'])
async def test_public_config_never_exposes_dev_password_outside_development(monkeypatch, environment):
    settings=Settings(app_env=environment, database_url='postgresql+asyncpg://user:password@database/test', redis_url='redis://cache/0', jwt_secret='test-secret-with-enough-characters', root_email='root@example.com', root_password='Test-password-123', dev_fixed_password_enabled=True, dev_auto_prefill_password=True, dev_fixed_password='Development-test-password', show_root_login_link_on_school_login=True)
    monkeypatch.setattr(main,'settings',settings)
    response=await main.public_config()
    development=environment=='development'
    assert response['dev_auto_prefill_password'] is development
    assert response['show_root_login_link'] is development
    assert response['dev_fixed_password']==('Development-test-password' if development else '')
