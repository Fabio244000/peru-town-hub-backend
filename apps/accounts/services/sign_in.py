import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from math import ceil
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.constants import (
    INVALID_CREDENTIALS,
    INVALID_CREDENTIALS_CODE,
    LOGIN_ATTEMPTS_EXHAUSTED,
    LOGIN_ATTEMPTS_EXHAUSTED_CODE,
    PASSWORD_LENGTH,
    PHONE_COUNTRY_CODE_MISSING,
    PHONE_INVALID_CODE,
)
from apps.accounts.dtos import SessionTokens
from apps.accounts.models import User
from apps.accounts.services.sessions import SessionService
from apps.accounts.validators import validate_phone, validate_username
from apps.core.constants import BUSINESS_TIME_ZONE
from apps.core.exceptions import (
    ApplicationError,
    TooManyRequestsError,
    UnauthorizedError,
)

logger = logging.getLogger(__name__)


class SignInService:
    """Signs a person in with their username or cellphone and their password."""

    def sign_in(self, *, identifier: str, password: str) -> tuple[str, SessionTokens]:
        """The username and the tokens of a new session."""
        now = timezone.now()
        account = self._account(identifier)
        if len(password) > PASSWORD_LENGTH[1]:
            # No account can have it: it is not compared, and spends no attempt.
            raise _invalid_credentials()
        with transaction.atomic():
            user = (
                User.objects.select_for_update().filter(account, is_active=True).first()
            )
            if user is None:
                refusal: ApplicationError = self._no_account(password)
            else:
                attempt = self._refusal(user, password, now)
                if attempt is None:
                    return user.username, self._signed_in(user)
                refusal = attempt
        # Raised after the commit, so the attempt it spent stays saved.
        raise refusal

    def _account(self, identifier: str) -> Q:
        """R2: what starts with "+" is a cellphone; anything else, a username."""
        value = identifier.strip()
        if value.startswith('+'):
            phone = ''.join(value.split())
            _validate(validate_phone, phone)
            return Q(phone=phone)
        username = value.lower()
        if username.isdigit():
            raise ValidationError(
                {
                    'identifier': ValidationError(
                        PHONE_COUNTRY_CODE_MISSING, code=PHONE_INVALID_CODE
                    )
                }
            )
        _validate(validate_username, username)
        return Q(username=username)

    def _no_account(self, password: str) -> ApplicationError:
        # A hash all the same: answering faster would tell the account does not exist.
        User().set_password(password)
        _log_security_event('sign_in_failed', None)
        return _invalid_credentials()

    def _refusal(
        self, user: User, password: str, now: datetime
    ) -> ApplicationError | None:
        """R11: the attempts of the day are checked before comparing the password."""
        today = timezone.localdate(now, ZoneInfo(BUSINESS_TIME_ZONE))
        failed = user.failed_logins if user.failed_logins_on == today else 0
        if failed >= settings.LOGIN_FAILED_ATTEMPTS_PER_DAY:
            _log_security_event('login_attempts_exhausted', user)
            return TooManyRequestsError(
                LOGIN_ATTEMPTS_EXHAUSTED.format(support_email=settings.SUPPORT_EMAIL),
                LOGIN_ATTEMPTS_EXHAUSTED_CODE,
                retry_after=_seconds_until_tomorrow(now),
            )
        if user.check_password(password):
            return None
        user.failed_logins = failed + 1
        user.failed_logins_on = today
        user.save(update_fields=['failed_logins', 'failed_logins_on'])
        _log_security_event('sign_in_failed', user)
        return _invalid_credentials()

    def _signed_in(self, user: User) -> SessionTokens:
        if user.failed_logins:
            user.failed_logins = 0
            user.failed_logins_on = None
            user.save(update_fields=['failed_logins', 'failed_logins_on'])
        return SessionService().open(user=user)


def _validate(validator: Callable[[str], None], value: str) -> None:
    """The validator's errors, under the field of the request."""
    try:
        validator(value)
    except ValidationError as error:
        raise ValidationError({'identifier': error.error_list}) from error


def _invalid_credentials() -> UnauthorizedError:
    return UnauthorizedError(INVALID_CREDENTIALS, INVALID_CREDENTIALS_CODE)


def _seconds_until_tomorrow(now: datetime) -> int:
    """Until 00:00 of the next day in Lima."""
    local = timezone.localtime(now, ZoneInfo(BUSINESS_TIME_ZONE))
    tomorrow = (local + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return ceil((tomorrow - local).total_seconds())


def _log_security_event(event: str, user: User | None) -> None:
    """Who, by the public uuid; never the username, cellphone or password written."""
    logger.warning(
        'Security event: %s',
        event,
        extra={'event': event, 'user': str(user.uuid) if user else None},
    )
