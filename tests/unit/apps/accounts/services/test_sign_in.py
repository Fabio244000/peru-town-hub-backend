import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
import time_machine
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import connection
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.constants import (
    INVALID_CREDENTIALS,
    INVALID_CREDENTIALS_CODE,
    LOGIN_ATTEMPTS_EXHAUSTED,
    LOGIN_ATTEMPTS_EXHAUSTED_CODE,
    PHONE_COUNTRY_CODE_MISSING,
    PHONE_INVALID,
    PHONE_INVALID_CODE,
    PHONE_INVALID_PREFIX,
    SESSION_CLAIM,
    USERNAME_HAS_ACCENTS,
    USERNAME_INVALID_CODE,
    USERNAME_LEADING_LETTERS_MISSING,
    USERNAME_TOO_SHORT,
)
from apps.accounts.dtos import SessionTokens
from apps.accounts.services.sign_in import SignInService
from apps.core.exceptions import TooManyRequestsError, UnauthorizedError
from tests.factories.accounts import (
    EXAMPLE_PASSWORD as PASSWORD,
)
from tests.factories.accounts import (
    EXAMPLE_PHONE as PHONE,
)
from tests.factories.accounts import (
    EXAMPLE_USERNAME as USERNAME,
)
from tests.factories.accounts import (
    UserFactory,
)

pytestmark = pytest.mark.django_db

LIMA = ZoneInfo('America/Lima')
WRONG_PASSWORD = 'Huanta#2025'
PERU_NUMBERING = PHONE_INVALID.format(
    country='Perú', digits=9, prefix=PHONE_INVALID_PREFIX.format(digit=9)
)


def sign_in(identifier: str, password: str) -> tuple[str, SessionTokens]:
    return SignInService().sign_in(identifier=identifier, password=password)


def fail(identifier: str = USERNAME, times: int = 1) -> None:
    for _ in range(times):
        with pytest.raises(UnauthorizedError):
            sign_in(identifier, WRONG_PASSWORD)


def format_errors(identifier: str) -> ValidationError:
    with pytest.raises(ValidationError) as exc_info:
        sign_in(identifier, PASSWORD)
    return exc_info.value


# R1, R2: the username or the cellphone, and the password.


def test_signs_in_with_the_username(account, is_open):
    username, tokens = sign_in(USERNAME, PASSWORD)

    assert username == USERNAME
    assert is_open(tokens)


def test_signs_in_with_the_cellphone_written_with_spaces(account, is_open):
    username, tokens = sign_in(' +51 987 654 321 ', PASSWORD)

    assert username == USERNAME
    assert is_open(tokens)


def test_signs_in_with_the_username_in_capitals(account):
    username, _ = sign_in('RosaQuispe2026', PASSWORD)

    assert username == USERNAME


def test_each_sign_in_opens_its_own_session(account, is_open):
    _, first = sign_in(USERNAME, PASSWORD)
    _, second = sign_in(PHONE, PASSWORD)

    sids = {AccessToken(tokens.access)[SESSION_CLAIM] for tokens in (first, second)}
    assert len(sids) == 2
    assert is_open(first)
    assert is_open(second)


# R3: the format of the username and the cellphone, with a content code (422).


@pytest.mark.parametrize(
    ('identifier', 'message'),
    [
        ('ro2saquispe', USERNAME_LEADING_LETTERS_MISSING),
        ('rosaq', USERNAME_TOO_SHORT.format(missing=3)),
        ('peñaloza12', USERNAME_HAS_ACCENTS),
    ],
)
def test_rejects_a_username_out_of_its_format(identifier, message):
    error = format_errors(identifier)

    assert error.message_dict == {'identifier': [message]}
    assert {e.code for e in error.error_dict['identifier']} == {USERNAME_INVALID_CODE}


@pytest.mark.parametrize(
    ('identifier', 'message'),
    [
        ('987654321', PHONE_COUNTRY_CODE_MISSING),
        ('+5198765432', PERU_NUMBERING),
    ],
)
def test_rejects_a_cellphone_out_of_its_format(identifier, message):
    error = format_errors(identifier)

    assert error.message_dict == {'identifier': [message]}
    assert {e.code for e in error.error_dict['identifier']} == {PHONE_INVALID_CODE}


def test_a_format_error_does_not_spend_an_attempt(account, stored_account):
    format_errors('+5198765432')

    assert stored_account(USERNAME)['failed_logins'] == 0


# R4, L5: the password is only compared, up to 50 characters.


def test_signs_in_with_a_password_that_breaks_the_current_sign_up_rules():
    UserFactory(username='rosaclave01', password='clave1234')

    username, _ = sign_in('rosaclave01', 'clave1234')

    assert username == 'rosaclave01'


def test_rejects_a_password_over_fifty_characters_without_spending_an_attempt(
    account, stored_account
):
    with pytest.raises(UnauthorizedError) as exc_info:
        sign_in(USERNAME, 'a' * 51)

    assert (exc_info.value.message, exc_info.value.code) == (
        INVALID_CREDENTIALS,
        INVALID_CREDENTIALS_CODE,
    )
    assert stored_account(USERNAME)['failed_logins'] == 0


def test_compares_a_password_of_fifty_characters(account, stored_account):
    with pytest.raises(UnauthorizedError):
        sign_in(USERNAME, 'a' * 50)

    assert stored_account(USERNAME)['failed_logins'] == 1


# R5: one single error, whether the account exists or not.


def test_rejects_a_wrong_password(account):
    with pytest.raises(UnauthorizedError) as exc_info:
        sign_in(USERNAME, WRONG_PASSWORD)

    assert (exc_info.value.message, exc_info.value.code) == (
        INVALID_CREDENTIALS,
        INVALID_CREDENTIALS_CODE,
    )


def test_rejects_an_account_that_does_not_exist_with_the_same_error(account):
    with pytest.raises(UnauthorizedError) as exc_info:
        sign_in('noexiste2026', PASSWORD)

    assert (exc_info.value.message, exc_info.value.code) == (
        INVALID_CREDENTIALS,
        INVALID_CREDENTIALS_CODE,
    )


def test_rejects_a_deactivated_account_with_the_same_error():
    UserFactory(username='rosainactiva', password=PASSWORD, is_active=False)

    with pytest.raises(UnauthorizedError) as exc_info:
        sign_in('rosainactiva', PASSWORD)

    assert exc_info.value.code == INVALID_CREDENTIALS_CODE


# R11, L6: 4 failed attempts a day per account, Peru's day.

NIGHT = datetime(2026, 12, 4, 22, 0, tzinfo=LIMA)


def test_a_wrong_password_spends_an_attempt_of_the_day(account, stored_account):
    with time_machine.travel(NIGHT, tick=False):
        fail()

    stored = stored_account(USERNAME)
    assert (stored['failed_logins'], stored['failed_logins_on']) == (1, NIGHT.date())


def test_an_account_that_does_not_exist_never_runs_out_of_attempts():
    fail('noexiste2026', times=5)

    with pytest.raises(UnauthorizedError) as exc_info:
        sign_in('noexiste2026', PASSWORD)

    assert exc_info.value.code == INVALID_CREDENTIALS_CODE


def test_the_username_and_the_cellphone_add_up_and_the_fifth_attempt_is_refused(
    account,
):
    with time_machine.travel(NIGHT, tick=False):
        fail(USERNAME, times=2)
        fail(PHONE, times=2)

        with pytest.raises(TooManyRequestsError) as exc_info:
            sign_in(USERNAME, PASSWORD)

    assert (exc_info.value.message, exc_info.value.code) == (
        LOGIN_ATTEMPTS_EXHAUSTED.format(support_email=settings.SUPPORT_EMAIL),
        LOGIN_ATTEMPTS_EXHAUSTED_CODE,
    )
    assert exc_info.value.retry_after == timedelta(hours=2).total_seconds()


def test_signs_in_at_the_fourth_attempt(account):
    fail(times=3)

    username, _ = sign_in(USERNAME, PASSWORD)

    assert username == USERNAME


def test_the_password_is_not_compared_once_the_attempts_ran_out(
    account, stored_account
):
    fail(times=4)

    with pytest.raises(TooManyRequestsError):
        sign_in(USERNAME, WRONG_PASSWORD)

    assert stored_account(USERNAME)['failed_logins'] == 4


def test_signs_in_again_from_midnight_in_lima(account):
    with time_machine.travel(NIGHT, tick=False):
        fail(times=4)
    with (
        time_machine.travel(datetime(2026, 12, 4, 23, 59, 59, tzinfo=LIMA), tick=False),
        pytest.raises(TooManyRequestsError) as exc_info,
    ):
        sign_in(USERNAME, PASSWORD)

    with time_machine.travel(datetime(2026, 12, 5, 0, 0, tzinfo=LIMA), tick=False):
        username, _ = sign_in(USERNAME, PASSWORD)

    assert exc_info.value.retry_after == 1
    assert username == USERNAME


def test_the_attempts_of_an_earlier_day_do_not_count(account, stored_account):
    with time_machine.travel(NIGHT, tick=False):
        fail(times=4)

    with time_machine.travel(NIGHT + timedelta(days=1), tick=False):
        fail()

    assert stored_account(USERNAME)['failed_logins'] == 1


def test_signing_in_resets_the_failed_attempts(account, stored_account):
    fail(times=3)

    sign_in(USERNAME, PASSWORD)

    stored = stored_account(USERNAME)
    assert (stored['failed_logins'], stored['failed_logins_on']) == (0, None)


@pytest.mark.django_db(transaction=True)
def test_simultaneous_attempts_never_compare_more_than_four_wrong_passwords(
    account, stored_account
):
    def attempt() -> str:
        try:
            sign_in(USERNAME, WRONG_PASSWORD)
        except (UnauthorizedError, TooManyRequestsError) as error:
            return error.code
        finally:
            connection.close()
        return 'signed_in'

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda _: attempt(), range(8)))

    assert sorted(codes) == sorted(
        [INVALID_CREDENTIALS_CODE] * 4 + [LOGIN_ATTEMPTS_EXHAUSTED_CODE] * 4
    )
    assert stored_account(USERNAME)['failed_logins'] == 4


# Security events: who failed, by the public uuid; never what was written.


def test_logs_a_failed_sign_in_without_what_was_written(
    account, stored_account, caplog
):
    with caplog.at_level(logging.WARNING):
        fail()

    [record] = [
        r for r in caplog.records if getattr(r, 'event', None) == 'sign_in_failed'
    ]
    assert record.user == str(stored_account(USERNAME)['uuid'])
    assert USERNAME not in caplog.text
    assert WRONG_PASSWORD not in caplog.text


def test_logs_an_account_that_ran_out_of_attempts(account, caplog):
    fail(times=4)

    with caplog.at_level(logging.WARNING), pytest.raises(TooManyRequestsError):
        sign_in(USERNAME, PASSWORD)

    assert any(
        getattr(r, 'event', None) == 'login_attempts_exhausted' for r in caplog.records
    )
