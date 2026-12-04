from datetime import datetime

from django.core.exceptions import ValidationError

from apps.accounts.constants import USERNAME_REQUIRED
from apps.accounts.models import Session, User
from apps.accounts.validators import validate_username


def username_is_available(*, username: str) -> bool:
    """Whether a username can still be taken; one out of its format is rejected."""
    username = username.strip()
    try:
        if not username:
            raise ValidationError(USERNAME_REQUIRED)
        validate_username(username)
    except ValidationError as error:
        raise ValidationError({'username': error.messages}) from error
    return not User.objects.filter(username=username).exists()


def user_of_open_session(*, sid: str, user_uuid: str, now: datetime) -> User | None:
    """The account a token speaks for, while its session is open; else None."""
    session = (
        Session.objects.open(now=now)
        .select_related('user')
        .filter(uuid=sid, user__uuid=user_uuid)
        .first()
    )
    return session.user if session else None
