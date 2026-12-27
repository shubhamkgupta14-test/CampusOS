"""Verify persisted school branding through real API dependencies in an isolated tenant."""
import asyncio
import uuid

import httpx
from sqlalchemy import delete, select

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token
from app.main import app
from app.modules.auth.models import User
from app.modules.root.models import School
from app.modules.root.service import THEMES


async def main():
    settings = get_settings()
    code = f"BRAND-{uuid.uuid4().hex[:10].upper()}"
    transport = httpx.ASGITransport(app=app)
    base_url = f"http://{settings.backend_host}:{settings.backend_port}"
    try:
        async with SessionLocal() as db:
            root = await db.scalar(select(User).where(User.email == settings.root_email, User.school_id.is_(None)))
            assert root and any(role.code == 'ROOT' for role in root.roles), 'Seed the Root/catalog first'
            root_token = create_access_token(user_id=str(root.id), role='ROOT', school_id=None)
        async with httpx.AsyncClient(transport=transport, base_url=base_url, headers={'Authorization': f'Bearer {root_token}'}) as client:
            response = await client.post('/api/v1/root/schools', json={
                'school_code': code, 'name': 'Branding verification', 'bundle_code': 'BASIC',
                'theme_preset': 'emerald', 'admin_name': 'Branding Admin',
                'admin_email': f'{code.lower()}@example.com',
            })
            assert response.status_code == 201, response.text
            school_id = uuid.UUID(response.json()['id'])
            assert response.json()['theme_config'] == THEMES['emerald']
        async with SessionLocal() as db:
            admin = await db.scalar(select(User).where(User.school_id == school_id))
            admin_token = create_access_token(user_id=str(admin.id), role='GLOBAL_ADMIN', school_id=str(school_id))
            school = await db.get(School, school_id)
            school.theme_config = {**school.theme_config, 'verification_metadata': {'preserved': True}}
            await db.commit()
        headers = {'Authorization': f'Bearer {admin_token}'}
        async with httpx.AsyncClient(transport=transport, base_url=base_url, headers=headers) as client:
            initial = await client.get('/api/v1/school/settings')
            assert initial.status_code == 200
            assert initial.json()['theme_config']['preset'] == 'emerald'
            updated = await client.patch('/api/v1/school/settings', json={'name': 'Updated school name', 'theme_preset': 'royal_indigo'})
            assert updated.status_code == 200, updated.text
            assert updated.json()['name'] == 'Updated school name'
            assert updated.json()['theme_config']['preset'] == 'royal_indigo'
            assert updated.json()['theme_config']['verification_metadata'] == {'preserved': True}
            invalid = await client.patch('/api/v1/school/settings', json={'name': 'Must not be saved', 'theme_preset': 'invalid'})
            assert invalid.status_code == 422
        # A fresh HTTP client and fresh database session must see the committed values.
        async with httpx.AsyncClient(transport=transport, base_url=base_url, headers=headers) as client:
            persisted = (await client.get('/api/v1/school/settings')).json()
            assert persisted['name'] == 'Updated school name'
            assert persisted['theme_config']['preset'] == 'royal_indigo'
            name_only = await client.patch('/api/v1/school/settings', json={'name': 'Final school name'})
            assert name_only.status_code == 200 and name_only.json()['theme_config']['preset'] == 'royal_indigo'
            legacy = await client.patch('/api/v1/school/theme', json={'theme_preset': 'sunset_amber'})
            assert legacy.status_code == 200
            assert legacy.json()['theme_config']['verification_metadata'] == {'preserved': True}
        async with SessionLocal() as db:
            saved = await db.get(School, school_id)
            assert saved.name == 'Final school name'
            assert saved.theme_config == {**THEMES['sunset_amber'], 'verification_metadata': {'preserved': True}}
        print('School branding verified: Root preset, atomic settings save, fresh-client persistence, validation and metadata preservation.')
    finally:
        async with SessionLocal() as db:
            await db.execute(delete(School).where(School.school_code == code))
            await db.commit()
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
