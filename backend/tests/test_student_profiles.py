import uuid
import pytest
from pydantic import ValidationError
from app.modules.admissions.profile_schemas import EnrollmentProfile, EnrollmentRequest, ResultInput


def profile():
    return dict(aadhaar='900000000001', father_name='Verification Father', father_aadhaar='900000000002',
        mother_name='Verification Mother', mother_aadhaar='900000000003', emergency_contact_name='Verification Contact', emergency_contact_phone='9999999999')


@pytest.mark.parametrize('field', ['aadhaar', 'father_name', 'father_aadhaar', 'mother_name', 'emergency_contact_name', 'emergency_contact_phone'])
def test_final_enrollment_requires_family_and_emergency_details(field):
    data = profile()
    data.pop(field)
    with pytest.raises(ValidationError):
        EnrollmentProfile(**data)


def test_other_new_details_and_birth_date_are_optional():
    data = EnrollmentRequest(full_name='Verification Student', guardian_name='Verification Guardian', guardian_phone='9999999999',
        academic_session_id=uuid.uuid4(), class_id=uuid.uuid4(), roll_no=1, profile=profile())
    assert data.dob is None and data.gender is None
    assert data.profile.address is None and data.profile.previous_marks is None


@pytest.mark.parametrize('value', ['123', '12345678901X', '1234 5678 9012'])
def test_aadhaar_has_exactly_twelve_digits(value):
    with pytest.raises(ValidationError):
        EnrollmentProfile(**{**profile(), 'aadhaar': value})


def test_student_and_parent_aadhaar_are_distinct():
    with pytest.raises(ValidationError):
        EnrollmentProfile(**{**profile(), 'father_aadhaar': profile()['aadhaar']})


@pytest.mark.parametrize('obtained,maximum', [('101', '100'), ('-1', '100'), ('1', '0'), ('NaN', '100'), ('1.111', '100')])
def test_invalid_subject_scores_are_rejected(obtained, maximum):
    with pytest.raises(ValidationError):
        ResultInput(enrollment_id=uuid.uuid4(), subject_id=uuid.uuid4(), assessment_name='Annual exam', marks_obtained=obtained, maximum_marks=maximum)


def test_mother_aadhaar_is_optional_but_supplied_value_is_validated():
    data=profile()
    data.pop('mother_aadhaar')
    assert EnrollmentProfile.model_validate(data).mother_aadhaar is None
    with pytest.raises(ValidationError):
        EnrollmentProfile.model_validate({**data,'mother_aadhaar':'123'})
