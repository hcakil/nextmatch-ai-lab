import pytest
from chat.profile import (
    NOT_STATED,
    QUESTIONS,
    SPECIALTY,
    VISA,
    Profile,
    ProfileUpdate,
    VisaStatus,
    merge,
    missing,
    question_for,
    to_candidate,
)


def test_new_profile_has_nothing_stated():
    profile = Profile()
    assert profile.visa_status is VisaStatus.UNSET
    assert missing(profile) == (SPECIALTY, VISA)


def test_details_over_two_messages():
    profile = merge(Profile(), ProfileUpdate(target_specialty="Cardiology"))
    profile = merge(profile, ProfileUpdate(mentioned_visa=True, visa_need="J-1"))
    assert profile.specialty == "Cardiology"
    assert profile.visa_status is VisaStatus.REQUIRED
    assert profile.visa_type == "J-1"


def test_no_visa_mentioned_stays_unset():
    profile = merge(Profile(), ProfileUpdate(target_specialty="Cardiology"))
    assert profile.visa_status is VisaStatus.UNSET
    assert missing(profile) == (VISA,)


def test_visa_value_without_the_flag_is_ignored():
    # the model must not be able to invent a visa need the user never spoke about
    profile = merge(Profile(), ProfileUpdate(mentioned_visa=False, visa_need="H-1B"))
    assert profile.visa_status is VisaStatus.UNSET
    assert profile.visa_type is None


@pytest.mark.parametrize("value", [None, "", "   "])
def test_stated_no_visa_is_none_not_unset(value):
    profile = merge(Profile(), ProfileUpdate(mentioned_visa=True, visa_need=value))
    assert profile.visa_status is VisaStatus.NONE
    assert profile.visa_type is None


def test_a_later_visa_type_replaces_the_old_one():
    profile = merge(Profile(), ProfileUpdate(mentioned_visa=True, visa_need="J-1"))
    profile = merge(profile, ProfileUpdate(mentioned_visa=True, visa_need="H-1B"))
    assert profile.visa_type == "H-1B"


def test_a_later_no_visa_clears_the_type():
    profile = merge(Profile(), ProfileUpdate(mentioned_visa=True, visa_need="J-1"))
    profile = merge(profile, ProfileUpdate(mentioned_visa=True, visa_need=None))
    assert profile.visa_status is VisaStatus.NONE
    assert profile.visa_type is None


def test_an_empty_update_keeps_everything():
    before = merge(
        Profile(),
        ProfileUpdate(
            target_specialty="Pediatrics",
            research_summary="Asthma in children",
            preferred_state="OH",
            mentioned_visa=True,
            visa_need="H-1B",
        ),
    )
    assert merge(before, ProfileUpdate()) == before


def test_blank_text_is_not_a_stated_value():
    before = Profile(specialty="Cardiology")
    after = merge(before, ProfileUpdate(target_specialty="  ", research_summary=""))
    assert after == before


def test_text_is_stripped():
    profile = merge(Profile(), ProfileUpdate(target_specialty="  Cardiology "))
    assert profile.specialty == "Cardiology"


def test_merge_does_not_change_the_old_profile():
    before = Profile()
    merge(before, ProfileUpdate(target_specialty="Cardiology"))
    assert before == Profile()


def test_missing_summary_and_state_do_not_block():
    profile = Profile(specialty="Cardiology", visa_status=VisaStatus.NONE)
    assert missing(profile) == ()


def test_missing_specialty_only():
    profile = Profile(visa_status=VisaStatus.REQUIRED, visa_type="J-1")
    assert missing(profile) == (SPECIALTY,)


def test_questions_name_the_missing_field():
    assert "specialty" in question_for((SPECIALTY,)).lower()
    assert "visa" in question_for((VISA,)).lower()
    both = question_for((SPECIALTY, VISA)).lower()
    assert "specialty" in both and "visa" in both


def test_every_missing_combination_has_one_question():
    for fields in [(SPECIALTY,), (VISA,), (SPECIALTY, VISA)]:
        assert question_for(fields) == QUESTIONS[fields]


def test_question_for_nothing_missing_is_an_error():
    with pytest.raises(ValueError):
        question_for(())


def test_to_candidate_with_a_visa():
    profile = Profile(
        specialty="Pediatrics",
        research_summary="Asthma in children",
        preferred_state="OH",
        visa_status=VisaStatus.REQUIRED,
        visa_type="H-1B",
    )
    candidate = to_candidate(profile)
    assert candidate.target_specialty == "Pediatrics"
    assert candidate.research_summary == "Asthma in children"
    assert candidate.visa_need == "H-1B"
    assert candidate.preferred_state == "OH"


def test_to_candidate_without_a_visa_is_none():
    profile = Profile(specialty="Cardiology", visa_status=VisaStatus.NONE)
    assert to_candidate(profile).visa_need is None


def test_to_candidate_without_a_summary_uses_the_fixed_text():
    profile = Profile(specialty="Cardiology", visa_status=VisaStatus.NONE)
    assert to_candidate(profile).research_summary == NOT_STATED


@pytest.mark.parametrize(
    "profile",
    [
        Profile(),
        Profile(specialty="Cardiology"),
        Profile(visa_status=VisaStatus.NONE),
    ],
)
def test_to_candidate_refuses_an_incomplete_profile(profile):
    with pytest.raises(ValueError):
        to_candidate(profile)
