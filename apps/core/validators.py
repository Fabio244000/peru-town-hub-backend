from django.core.validators import RegexValidator

from apps.core.constants import SWITCH_NAME_INVALID, SWITCH_NAME_PATTERN

validate_switch_name = RegexValidator(SWITCH_NAME_PATTERN, SWITCH_NAME_INVALID)
