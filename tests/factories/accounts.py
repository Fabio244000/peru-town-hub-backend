from datetime import timedelta

import factory
from django.utils import timezone

TEST_PASSWORD = 'una-contrasena-de-prueba'


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'accounts.User'

    username = factory.Sequence(lambda n: f'usuario{n:04d}')
    email = factory.Sequence(lambda n: f'user{n}@mail.com')
    password = factory.django.Password(TEST_PASSWORD)


class SessionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'accounts.Session'

    user = factory.SubFactory(UserFactory)
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=7))


# The example account of the sign-in criteria.
EXAMPLE_USERNAME = 'rosaquispe2026'
EXAMPLE_PHONE = '+51987654321'
EXAMPLE_PASSWORD = 'Huanta#2026'
