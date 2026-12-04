from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.constants import USERNAME_LEADING_LETTERS_MISSING, USERNAME_REQUIRED
from apps.accounts.selectors import user_of_open_session, username_is_available
from tests.factories.accounts import SessionFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_a_username_nobody_has_is_available():
    assert username_is_available(username=' rosaquispe2026 ') is True


def test_a_username_already_taken_is_not_available():
    UserFactory(username='rosaquispe2026')

    assert username_is_available(username='rosaquispe2026') is False


def test_asks_for_a_missing_username():
    with pytest.raises(ValidationError) as exc_info:
        username_is_available(username='  ')

    assert exc_info.value.message_dict == {'username': [USERNAME_REQUIRED]}


def test_a_username_out_of_its_format_is_rejected_before_looking_for_it():
    with pytest.raises(ValidationError) as exc_info:
        username_is_available(username='ro2saquispe')

    assert exc_info.value.message_dict == {
        'username': [USERNAME_LEADING_LETTERS_MISSING]
    }


def test_finds_the_user_of_an_open_session():
    session = SessionFactory()

    user = user_of_open_session(
        sid=str(session.uuid), user_uuid=str(session.user.uuid), now=timezone.now()
    )

    assert user == session.user


@pytest.mark.parametrize(
    'dead',
    [
        {'revoked_at': timezone.now()},
        {'expires_at': timezone.now() - timedelta(seconds=1)},
        {'user__is_active': False},
    ],
)
def test_a_dead_session_has_no_user(dead):
    session = SessionFactory(**dead)

    user = user_of_open_session(
        sid=str(session.uuid), user_uuid=str(session.user.uuid), now=timezone.now()
    )

    assert user is None


def test_a_session_never_answers_for_another_user():
    session = SessionFactory()

    user = user_of_open_session(
        sid=str(session.uuid), user_uuid=str(UserFactory().uuid), now=timezone.now()
    )

    assert user is None
