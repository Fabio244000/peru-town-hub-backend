import factory


class SwitchFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'core.Switch'

    name = factory.Sequence(lambda n: f'switch_{n:04d}')
    enabled = True
