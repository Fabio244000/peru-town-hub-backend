import logging

from apps.core.models import Switch

logger = logging.getLogger(__name__)


def switch_is_on(*, name: str) -> bool:
    """Whether an operation may run; without its row it counts as off."""
    enabled = Switch.objects.filter(name=name).values_list('enabled', flat=True).first()
    if enabled is None:
        logger.warning('Switch %s does not exist: it counts as off', name)
        return False
    return enabled
