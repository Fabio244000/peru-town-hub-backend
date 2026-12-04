from collections.abc import Callable
from typing import Any

import pytest
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.constants import SESSION_CLAIM
from apps.accounts.dtos import NewAccount, RegisteredAccount, SessionTokens
from apps.accounts.models import Session, User
from apps.accounts.selectors import user_of_open_session
from apps.accounts.services.registration import AccountRegistrationService
from apps.core.models import Switch
from tests.factories.accounts import EXAMPLE_PASSWORD, EXAMPLE_PHONE, EXAMPLE_USERNAME


@pytest.fixture
def sign_up() -> Callable[[], RegisteredAccount]:
    """Signs the example account up through its service."""

    def register() -> RegisteredAccount:
        return AccountRegistrationService().register(
            account=NewAccount(
                first_names='Rosa Elena',
                last_names='Quispe Huamán',
                username=EXAMPLE_USERNAME,
                password=EXAMPLE_PASSWORD,
                phone_country_code='+51',
                phone_number=EXAMPLE_PHONE.removeprefix('+51'),
            )
        )

    return register


@pytest.fixture
def account(sign_up: Callable[[], RegisteredAccount]) -> RegisteredAccount:
    return sign_up()


@pytest.fixture
def deactivate() -> Callable[[str], None]:
    """Deactivates an account, as the admin does."""

    def off(username: str) -> None:
        User.objects.filter(username=username).update(is_active=False)

    return off


@pytest.fixture
def is_open() -> Callable[[SessionTokens], bool]:
    """Whether the session of a pair of tokens is still open, as every API sees it."""

    def check(tokens: SessionTokens) -> bool:
        access = AccessToken(tokens.access, verify=False)  # type: ignore[arg-type]
        user = user_of_open_session(
            sid=access[SESSION_CLAIM], user_uuid=access['user_id'], now=timezone.now()
        )
        return user is not None

    return check


@pytest.fixture
def stored_account() -> Callable[[str], dict[str, Any] | None]:
    """The only place of these tests that reads the model."""

    def read(username: str) -> dict[str, Any] | None:
        user = User.objects.filter(username=username).first()
        if user is None:
            return None
        return {
            'uuid': user.uuid,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'password': user.password,
            'phone': user.phone,
            'phone_status': user.phone_status,
            'policies_accepted_at': user.policies_accepted_at,
            'date_joined': user.date_joined,
            'failed_logins': user.failed_logins,
            'failed_logins_on': user.failed_logins_on,
        }

    return read


@pytest.fixture
def count_accounts() -> Callable[[], int]:
    return User.objects.count


@pytest.fixture
def count_sessions() -> Callable[[], int]:
    return Session.objects.count


@pytest.fixture
def turn_off() -> Callable[[str], None]:
    """Turns a switch off, as the admin does."""

    def off(name: str) -> None:
        Switch.objects.filter(name=name).update(enabled=False)

    return off
