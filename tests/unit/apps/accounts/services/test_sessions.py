import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
import time_machine
from django.db import connection
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.accounts.constants import PURGE_SESSIONS_SWITCH, SESSION_CLAIM
from apps.accounts.dtos import SessionTokens
from apps.accounts.services.sessions import SessionService
from apps.accounts.services.sign_in import SignInService
from apps.core.constants import AUTHENTICATION_FAILED_CODE, UNAUTHENTICATED_MESSAGE
from apps.core.exceptions import UnauthorizedError
from tests.factories.accounts import EXAMPLE_PASSWORD, EXAMPLE_USERNAME

pytestmark = pytest.mark.django_db

MONDAY = datetime(2026, 12, 7, 15, 0, tzinfo=UTC)


def renew(tokens: SessionTokens) -> SessionTokens:
    return SessionService().refresh(refresh_token=tokens.refresh)


def close(tokens: SessionTokens) -> None:
    access = AccessToken(tokens.access)  # type: ignore[arg-type]
    SessionService().close(sid=access[SESSION_CLAIM])


def sign_in() -> SessionTokens:
    _, tokens = SignInService().sign_in(
        identifier=EXAMPLE_USERNAME, password=EXAMPLE_PASSWORD
    )
    return tokens


def assert_refused(tokens: SessionTokens) -> None:
    with pytest.raises(UnauthorizedError) as exc_info:
        renew(tokens)
    assert (exc_info.value.message, exc_info.value.code) == (
        UNAUTHENTICATED_MESSAGE,
        AUTHENTICATION_FAILED_CODE,
    )


# R7, L1, L2: 30 minutes active, renewed with use, 7 days without use.


def test_renewing_gives_a_new_pair_of_the_same_session(account, is_open):
    renewed = renew(account.tokens)

    assert renewed.refresh != account.tokens.refresh
    assert renewed.expires_in == 30 * 60
    assert (
        AccessToken(renewed.access)[SESSION_CLAIM]
        == AccessToken(account.tokens.access)[SESSION_CLAIM]
    )
    assert is_open(renewed)


def test_a_session_in_use_lasts_beyond_seven_days(account, is_open):
    with time_machine.travel(MONDAY, tick=False):
        tokens = sign_in()
    with time_machine.travel(MONDAY + timedelta(days=5), tick=False):
        tokens = renew(tokens)

    with time_machine.travel(MONDAY + timedelta(days=11), tick=False):
        renewed = renew(tokens)
        assert is_open(renewed)

    refresh = RefreshToken(renewed.refresh, verify=False)
    assert refresh['exp'] - refresh['iat'] == timedelta(days=7).total_seconds()


def test_a_session_unused_for_seven_days_expires(account, is_open):
    with time_machine.travel(MONDAY, tick=False):
        tokens = sign_in()

    with time_machine.travel(MONDAY + timedelta(days=7, seconds=10), tick=False):
        assert_refused(tokens)
        assert not is_open(tokens)


def test_the_session_of_a_new_account_follows_the_same_rules(sign_up):
    with time_machine.travel(MONDAY, tick=False):
        registered = sign_up()

    with time_machine.travel(MONDAY + timedelta(days=8), tick=False):
        assert_refused(registered.tokens)


def test_a_rotated_refresh_no_longer_works_and_closes_its_session(account, is_open):
    renewed = renew(account.tokens)

    assert_refused(account.tokens)

    assert not is_open(renewed)
    assert_refused(renewed)


def test_logs_a_reused_refresh_token(account, caplog):
    renew(account.tokens)

    with caplog.at_level(logging.WARNING), pytest.raises(UnauthorizedError):
        renew(account.tokens)

    assert any(
        getattr(r, 'event', None) == 'refresh_token_reused' for r in caplog.records
    )


@pytest.mark.parametrize('kind', ['garbage', 'access'])
def test_refuses_what_is_not_a_refresh_token(account, kind):
    raw = 'not-a-token' if kind == 'garbage' else account.tokens.access

    assert_refused(SessionTokens(access='', refresh=raw, expires_in=0))


def test_refuses_the_refresh_of_a_deactivated_account(account, deactivate):
    deactivate(EXAMPLE_USERNAME)

    assert_refused(account.tokens)


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_renewals_with_one_refresh_give_one_pair(account):
    def attempt() -> str:
        try:
            renew(account.tokens)
        except UnauthorizedError as error:
            return error.code
        finally:
            connection.close()
        return 'renewed'

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))

    assert sorted(results) == [AUTHENTICATION_FAILED_CODE, 'renewed']


# R8, N2: closing a session ends it, and only it.


def test_closing_a_session_stops_its_tokens(account, is_open):
    close(account.tokens)

    assert not is_open(account.tokens)
    assert_refused(account.tokens)


def test_closing_a_session_keeps_the_others_open(account, is_open):
    other = sign_in()

    close(account.tokens)

    assert is_open(other)
    assert is_open(renew(other))


# The daily purge.


def test_the_purge_deletes_dead_sessions_and_keeps_open_ones(
    account, is_open, count_sessions
):
    close(account.tokens)
    with time_machine.travel(MONDAY, tick=False):
        sign_in()
    with time_machine.travel(MONDAY + timedelta(days=8), tick=False):
        alive = sign_in()

        deleted = SessionService().purge()

        assert deleted == 2
        assert count_sessions() == 1
        assert is_open(alive)


def test_the_purge_does_nothing_while_its_switch_is_off(
    account, turn_off, count_sessions, caplog
):
    close(account.tokens)
    turn_off(PURGE_SESSIONS_SWITCH)

    with caplog.at_level(logging.INFO):
        deleted = SessionService().purge()

    assert deleted is None
    assert count_sessions() == 1
    assert PURGE_SESSIONS_SWITCH in caplog.text
