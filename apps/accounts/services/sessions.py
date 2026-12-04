import logging
from datetime import datetime
from typing import Any

from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import datetime_from_epoch

from apps.accounts.constants import PURGE_SESSIONS_SWITCH, SESSION_CLAIM
from apps.accounts.dtos import SessionTokens
from apps.accounts.models import Session, User
from apps.core.constants import AUTHENTICATION_FAILED_CODE, UNAUTHENTICATED_MESSAGE
from apps.core.exceptions import UnauthorizedError
from apps.core.selectors import switch_is_on

logger = logging.getLogger(__name__)


class ReusedRefreshTokenError(TokenError):
    """A refresh token presented after its rotation: it is taken as stolen."""

    def __init__(self, payload: dict[str, Any]) -> None:
        super().__init__('Token is blacklisted')
        self.sid = payload.get(SESSION_CLAIM)
        self.user = payload.get(jwt_settings.USER_ID_CLAIM)


class SessionRefreshToken(RefreshToken):
    """A refresh token that tells a reused token from an invalid one."""

    def check_blacklist(self) -> None:
        try:
            super().check_blacklist()
        except TokenError as error:
            raise ReusedRefreshTokenError(self.payload) from error


class SessionService:
    """The session of each device: opened, renewed, closed and purged."""

    def open(self, *, user: User) -> SessionTokens:
        now = timezone.now()
        refresh = SessionRefreshToken.for_user(user)
        session = Session(
            user=user,
            expires_at=datetime_from_epoch(refresh['exp']),
            created_at=now,
            updated_at=now,
        )
        session.full_clean(validate_unique=False, validate_constraints=False)
        session.save()
        refresh[SESSION_CLAIM] = str(session.uuid)
        return _tokens(refresh)

    def refresh(self, *, refresh_token: str) -> SessionTokens:
        now = timezone.now()
        try:
            return self._rotate(refresh_token, now)
        except ReusedRefreshTokenError as error:
            if error.sid is not None:
                self.close(sid=error.sid)
            logger.warning(
                'Security event: %s',
                'refresh_token_reused',
                extra={'event': 'refresh_token_reused', 'user': error.user},
            )
            raise _session_ended() from error
        except TokenError as error:
            raise _session_ended() from error

    def close(self, *, sid: str) -> None:
        now = timezone.now()
        Session.objects.filter(uuid=sid, revoked_at__isnull=True).update(
            revoked_at=now, updated_at=now
        )

    def purge(self) -> int | None:
        """Deletes the dead sessions; None when its switch is off."""
        if not switch_is_on(name=PURGE_SESSIONS_SWITCH):
            logger.info('Purge of sessions skipped: %s is off', PURGE_SESSIONS_SWITCH)
            return None
        deleted, _ = Session.objects.dead(now=timezone.now()).delete()
        logger.info('Purge of sessions: %s deleted', deleted)
        return deleted

    @transaction.atomic
    def _rotate(self, raw: str, now: datetime) -> SessionTokens:
        refresh = SessionRefreshToken(raw)  # type: ignore[arg-type]
        session = self._locked_open_session(refresh.get(SESSION_CLAIM), now)
        # A renewal with the same token may have rotated it while this one waited.
        refresh.check_blacklist()
        refresh.blacklist()
        refresh.set_jti()
        refresh.set_exp()
        refresh.set_iat()
        refresh.outstand()
        session.expires_at = datetime_from_epoch(refresh['exp'])
        session.updated_at = now
        session.save(update_fields=['expires_at', 'updated_at'])
        return _tokens(refresh)

    def _locked_open_session(self, sid: str | None, now: datetime) -> Session:
        if sid is None:
            raise _session_ended()
        session = (
            Session.objects.open(now=now)
            .select_for_update(of=('self',))
            .filter(uuid=sid)
            .first()
        )
        if session is None:
            raise _session_ended()
        return session


def _tokens(refresh: RefreshToken) -> SessionTokens:
    return SessionTokens(
        access=str(refresh.access_token),
        refresh=str(refresh),
        expires_in=int(jwt_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
    )


def _session_ended() -> UnauthorizedError:
    return UnauthorizedError(UNAUTHENTICATED_MESSAGE, AUTHENTICATION_FAILED_CODE)
