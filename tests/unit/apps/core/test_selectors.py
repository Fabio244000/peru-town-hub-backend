import logging

import pytest

from apps.core.selectors import switch_is_on
from tests.factories.core import SwitchFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('enabled', [True, False])
def test_tells_whether_a_switch_is_on(enabled):
    SwitchFactory(name='some_operation', enabled=enabled)

    assert switch_is_on(name='some_operation') is enabled


def test_a_missing_switch_counts_as_off_and_is_logged(caplog):
    with caplog.at_level(logging.WARNING):
        on = switch_is_on(name='missing_operation')

    assert on is False
    [record] = [r for r in caplog.records if 'missing_operation' in r.getMessage()]
    assert record.levelno == logging.WARNING


def test_the_daily_purge_of_sessions_starts_on():
    assert switch_is_on(name='purge_sessions') is True
