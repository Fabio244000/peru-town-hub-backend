import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from tests.factories.core import SwitchFactory

pytestmark = pytest.mark.django_db

NAMES_OUT_OF_PATTERN = ['ab', 'Purge', '1purge', 'purge-sessions', '_purge']


@pytest.mark.parametrize('name', ['abc', 'a' * 50, 'purge_sessions2'])
def test_accepts_a_switch_name_in_its_format(name):
    switch = SwitchFactory.build(name=name)

    switch.full_clean()


@pytest.mark.parametrize('name', [*NAMES_OUT_OF_PATTERN, 'a' * 51])
def test_rejects_a_switch_name_out_of_its_format(name):
    switch = SwitchFactory.build(name=name)

    with pytest.raises(ValidationError) as exc_info:
        switch.full_clean()

    assert list(exc_info.value.message_dict) == ['name']


@pytest.mark.parametrize('name', NAMES_OUT_OF_PATTERN)
def test_the_database_rejects_a_switch_name_out_of_its_format(name):
    with pytest.raises(IntegrityError, match='core_switch_name_pattern'):
        SwitchFactory(name=name)


def test_the_database_rejects_a_duplicate_switch_name():
    SwitchFactory(name='purge_sessions_test')

    with pytest.raises(IntegrityError, match='core_switch_name_unique'):
        SwitchFactory(name='purge_sessions_test')
