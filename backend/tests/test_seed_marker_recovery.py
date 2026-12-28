import asyncio
import uuid
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.seed_academic_demo import build_academic_plan, legacy_annual_plan, marked_demo_school, recoverable_seed_marker


@pytest.fixture(scope='module')
def legacy():
    return build_academic_plan(2026, 'DEMO-CAMPUS', today=date(2025, 1, 1))


def database_for(plan, missing_group=None):
    groups = [plan.sessions, plan.classes, plan.students, plan.enrollments]
    db = SimpleNamespace(scalars=AsyncMock())
    responses = []
    for index, records in enumerate(groups):
        identifiers = [record.id for record in records]
        if missing_group == index:
            identifiers = identifiers[1:]
        responses.append(SimpleNamespace(all=lambda values=identifiers: values))
    db.scalars.side_effect = responses
    return db


def test_renamed_demo_is_recognized_from_original_generated_identity(legacy):
    expected = legacy_annual_plan(legacy.school.id, 'RDHS')
    assert expected is not None
    assert expected.school.school_code == 'DEMO-CAMPUS'
    assert {item.id for item in expected.enrollments} == {item.id for item in legacy.enrollments}


def test_legacy_seed_year_is_recovered_independently_of_requested_reset_year():
    old = build_academic_plan(2025, 'RDHS', today=date(2024, 1, 1))
    assert legacy_annual_plan(old.school.id, 'RDHS').school.theme_config['demo_seed']['year'] == 2025


def test_all_generated_record_groups_are_required_before_recovery(legacy):
    school = SimpleNamespace(id=legacy.school.id, school_code='RDHS', theme_config={'preset': 'sunset_amber'})
    db = database_for(legacy)
    marker = asyncio.run(recoverable_seed_marker(db, school))
    assert marker == dict(kind='academic', year=2026, recovered=True, original_school_code='DEMO-CAMPUS')
    assert db.scalars.await_count == 4
    assert school.theme_config == {'preset': 'sunset_amber'}  # Recognition performs no write.


@pytest.mark.parametrize('missing_group', range(4))
def test_partial_fingerprint_cannot_authorize_reset(legacy, missing_group):
    school = SimpleNamespace(id=legacy.school.id, school_code='RDHS', theme_config={})
    assert asyncio.run(recoverable_seed_marker(database_for(legacy, missing_group), school)) is None


def test_manual_school_with_same_name_and_code_is_not_recognized():
    school = SimpleNamespace(id=uuid.uuid4(), school_code='RDHS', name='R D H S School', theme_config={'preset': 'sunset_amber'})
    db = SimpleNamespace(scalars=AsyncMock())
    assert not marked_demo_school(school)
    assert asyncio.run(recoverable_seed_marker(db, school)) is None
    db.scalars.assert_not_awaited()


@pytest.mark.parametrize('marker', ['academic', True, [], {'kind': 'unrelated'}])
def test_malformed_or_unrelated_marker_does_not_bypass_ownership_guard(legacy, marker):
    school = SimpleNamespace(id=legacy.school.id, school_code='RDHS', theme_config={'demo_seed': marker})
    assert not marked_demo_school(school)
    assert asyncio.run(recoverable_seed_marker(database_for(legacy), school)) is None


def test_valid_demo_marker_still_allows_normal_replacement(legacy):
    assert marked_demo_school(legacy.school)
