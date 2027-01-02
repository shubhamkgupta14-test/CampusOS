import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from app.modules.timetable import router


@pytest.mark.asyncio
async def test_first_period_preserves_current_teacher_details_and_explains_ineligible_class_teacher(monkeypatch):
    school, session, class_id, section, subject, current, designated, other = [uuid.uuid4() for _ in range(8)]
    slot = SimpleNamespace(id=uuid.uuid4(), class_id=class_id, section_id=section, teacher_id=current, subject_id=subject, weekday=0, period_number=1, start_minute=540, end_minute=580)
    teachers = [SimpleNamespace(id=id, full_name=name, assigned_class_id=class_id if id == designated else None, assigned_section_id=section if id == designated else None, eligible_class_sections=[{'class_id':str(class_id),'section_id':str(section)}]) for id,name in [(current,'Saved Teacher'),(designated,'Class Teacher'),(other,'Other Teacher')]]
    monkeypatch.setattr(router,'cell_context',AsyncMock(return_value=([0],{'period_number':1,'start_minute':540,'end_minute':580},[slot],[])))
    monkeypatch.setattr(router,'check_class_lesson',AsyncMock())
    def rows(values):
        return SimpleNamespace(all=lambda: values)
    db=SimpleNamespace(scalar=AsyncMock(return_value=subject),scalars=AsyncMock(side_effect=[rows(teachers),rows([])]),execute=AsyncMock(side_effect=[rows([(current,subject),(other,subject)]),rows([(class_id,'5')]),rows([(section,'A')]),rows([(subject,'Math')])]))
    result=await router.available_teachers(db,SimpleNamespace(school_id=school),session,class_id,0,1,subject,section)
    assert [row['id'] for row in result['teachers']]==[str(current),str(designated)]
    saved, class_teacher = result['teachers']
    assert saved['status']=='CURRENT' and not saved['can_assign'] and not saved['can_swap']
    assert saved['assignments'][0]['subject_name']=='Math' and saved['assignments'][0]['class_name']=='5'
    assert 'first period' in saved['reason']
    assert class_teacher['status']=='INELIGIBLE' and 'not qualified' in class_teacher['reason']
    assert not result['available']


@pytest.mark.asyncio
async def test_first_period_write_still_requires_designated_class_teacher():
    school, session, class_id, section, subject, designated, other = [uuid.uuid4() for _ in range(7)]
    db=SimpleNamespace(scalar=AsyncMock(return_value=subject),scalars=AsyncMock(return_value=SimpleNamespace(all=lambda:[designated])))
    with pytest.raises(HTTPException) as error:
        await router.check_class_lesson(db,SimpleNamespace(school_id=school),session,class_id,section,1,subject,other)
    assert error.value.status_code==409
