from django.db import models
from django.utils import timezone

from apps.core.constants import (
    SWITCH_DESCRIPTION_LABEL,
    SWITCH_DESCRIPTION_MAX_LENGTH,
    SWITCH_ENABLED_LABEL,
    SWITCH_NAME_LABEL,
    SWITCH_NAME_MAX_LENGTH,
    SWITCH_NAME_PATTERN,
    SWITCH_UPDATED_AT_LABEL,
    SWITCH_VERBOSE_NAME,
    SWITCH_VERBOSE_NAME_PLURAL,
)
from apps.core.validators import validate_switch_name


class Switch(models.Model):
    """Turns an operation on or off without a deploy."""

    name = models.CharField(
        SWITCH_NAME_LABEL,
        max_length=SWITCH_NAME_MAX_LENGTH,
        validators=[validate_switch_name],
    )
    enabled = models.BooleanField(SWITCH_ENABLED_LABEL)
    description = models.CharField(
        SWITCH_DESCRIPTION_LABEL, max_length=SWITCH_DESCRIPTION_MAX_LENGTH, blank=True
    )
    # Not the base model of common: core imports no other module.
    updated_at = models.DateTimeField(SWITCH_UPDATED_AT_LABEL, default=timezone.now)

    class Meta:
        verbose_name = SWITCH_VERBOSE_NAME
        verbose_name_plural = SWITCH_VERBOSE_NAME_PLURAL
        constraints = [
            models.UniqueConstraint(fields=['name'], name='core_switch_name_unique'),
            models.CheckConstraint(
                condition=models.Q(name__regex=SWITCH_NAME_PATTERN),
                name='core_switch_name_pattern',
            ),
        ]

    def __str__(self) -> str:
        return self.name
