import logging

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories.accounts import TEST_PASSWORD, UserFactory

pytestmark = pytest.mark.django_db


def test_staff_signs_in_to_the_admin_with_username_and_password(client):
    user = UserFactory(is_staff=True)

    response = client.post(
        reverse('admin:login'),
        {'username': user.username, 'password': TEST_PASSWORD},
    )

    assert response.status_code == 302
    assert client.get(reverse('admin:index')).status_code == 200


def test_a_failed_sign_in_to_the_admin_is_logged_without_who_tried(client, caplog):
    user = UserFactory(is_staff=True)

    with caplog.at_level(logging.WARNING):
        client.post(
            reverse('admin:login'),
            {'username': user.username, 'password': 'not-the-password'},
        )

    [record] = [
        r for r in caplog.records if getattr(r, 'event', None) == 'sign_in_failed'
    ]
    assert record.levelno == logging.WARNING
    assert user.username not in caplog.text
    assert 'not-the-password' not in caplog.text


@pytest.fixture
def admin_client_of_staff(client):
    client.force_login(UserFactory(is_staff=True, is_superuser=True))
    return client


def test_staff_lists_the_accounts(admin_client_of_staff):
    UserFactory(
        username='rosaquispe2026', phone='+51987654321', phone_status='unverified'
    )

    response = admin_client_of_staff.get(reverse('admin:accounts_user_changelist'))

    assert response.status_code == 200
    assert 'rosaquispe2026' in response.content.decode()


def test_staff_sees_the_accepted_policies_but_cannot_change_them(
    admin_client_of_staff,
):
    accepted = timezone.now()
    user = UserFactory(
        username='rosaquispe2026',
        password='Huanta#2026',
        phone='+51987654321',
        phone_status='unverified',
        policies_accepted_at=accepted,
    )

    response = admin_client_of_staff.get(
        reverse('admin:accounts_user_change', args=[user.pk])
    )

    form = response.context['adminform'].form
    content = response.content.decode()
    assert response.status_code == 200
    assert '+51987654321' in content
    assert 'policies_accepted_at' not in form.fields
    assert 'aceptó las políticas' in content.lower()


def test_staff_never_sees_a_readable_password(admin_client_of_staff):
    user = UserFactory(username='rosaquispe2026', password='Huanta#2026')

    response = admin_client_of_staff.get(
        reverse('admin:accounts_user_change', args=[user.pk])
    )

    content = response.content.decode()
    assert 'Huanta#2026' not in content
    assert user.password not in content
