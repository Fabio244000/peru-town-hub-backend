from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.accounts.constants import PURGE_SESSIONS_HELP
from apps.accounts.services.sessions import SessionService


class Command(BaseCommand):
    help = PURGE_SESSIONS_HELP

    def handle(self, *args: str, **options: object) -> None:
        if SessionService().purge() is not None:
            call_command('flushexpiredtokens')
