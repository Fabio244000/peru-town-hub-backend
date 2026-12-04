import logging
from datetime import UTC, datetime, timedelta

import pytest
import time_machine
from django.core.management import call_command
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.accounts.constants import PURGE_SESSIONS_SWITCH
from apps.accounts.models import Session
from apps.core.models import Switch
from tests.factories.accounts import SessionFactory

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def outstanding_token(expires_at: datetime) -> OutstandingToken:
    return OutstandingToken.objects.create(
        jti=f'jti-{expires_at.timestamp()}',
        token='token',
        user=None,
        created_at=expires_at - timedelta(days=7),
        expires_at=expires_at,
    )


@time_machine.travel(NOW, tick=False)
def test_deletes_dead_sessions_and_expired_tokens(caplog):
    alive = SessionFactory(expires_at=NOW + timedelta(days=1))
    SessionFactory(expires_at=NOW - timedelta(seconds=1))
    SessionFactory(expires_at=NOW + timedelta(days=1), revoked_at=NOW)
    current = outstanding_token(NOW + timedelta(days=1))
    outstanding_token(NOW - timedelta(seconds=1))

    with caplog.at_level(logging.INFO):
        call_command('purge_sessions')

    assert list(Session.objects.all()) == [alive]
    assert list(OutstandingToken.objects.all()) == [current]
    assert 'Purge of sessions: 2 deleted' in caplog.text


@time_machine.travel(NOW, tick=False)
def test_deletes_nothing_while_its_switch_is_off(caplog):
    Switch.objects.filter(name=PURGE_SESSIONS_SWITCH).update(enabled=False)
    SessionFactory(expires_at=NOW - timedelta(seconds=1))
    outstanding_token(NOW - timedelta(seconds=1))

    with caplog.at_level(logging.INFO):
        call_command('purge_sessions')

    assert Session.objects.count() == 1
    assert OutstandingToken.objects.count() == 1
    assert f'{PURGE_SESSIONS_SWITCH} is off' in caplog.text
