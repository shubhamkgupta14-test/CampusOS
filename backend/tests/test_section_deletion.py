import asyncio
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import pytest
from app.modules.core_setup.router import remove

@pytest.mark.parametrize('remaining,keep_class,delete_parent', [(1, False, False), (0, False, True), (0, True, False)])
def test_section_deletion_removes_parent_only_when_last(remaining, keep_class, delete_parent):
    school_id = uuid.uuid4()
    parent = SimpleNamespace(id=uuid.uuid4())
    section = SimpleNamespace(id=uuid.uuid4(), class_id=parent.id)
    db = AsyncMock()
    db.scalar.side_effect = [parent, remaining]
    with patch('app.modules.core_setup.router.tenant_item', AsyncMock(return_value=section)):
        asyncio.run(remove('sections', section.id, db, SimpleNamespace(school_id=school_id), keep_class))
    assert db.delete.await_count == (2 if delete_parent else 1)
    if delete_parent:
        assert db.delete.await_args.args[0] is parent
    db.commit.assert_awaited_once()
