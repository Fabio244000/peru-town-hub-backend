import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.urls import reverse

from apps.core.selectors import switch_is_on
from tests.factories.accounts import UserFactory
from tests.factories.core import SwitchFactory

pytestmark = pytest.mark.django_db


def test_staff_turns_a_switch_off_and_the_admin_records_who(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    switch = SwitchFactory(name='some_operation', enabled=True)
    client.force_login(staff)

    response = client.post(
        reverse('admin:core_switch_change', args=[switch.pk]),
        {'name': 'some_operation', 'description': 'Algo que se detiene.'},
    )

    assert response.status_code == 302
    assert switch_is_on(name='some_operation') is False
    entry = LogEntry.objects.get(object_id=str(switch.pk))
    assert (entry.user, entry.action_flag) == (staff, CHANGE)


def test_saving_a_switch_records_when_it_changed(client):
    client.force_login(UserFactory(is_staff=True, is_superuser=True))
    switch = SwitchFactory(name='some_operation', enabled=True)
    before = switch.updated_at

    client.post(
        reverse('admin:core_switch_change', args=[switch.pk]),
        {'name': 'some_operation', 'description': ''},
    )

    switch.refresh_from_db()
    assert switch.updated_at > before
