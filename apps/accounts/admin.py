from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.translation import gettext_lazy as _

from apps.accounts.constants import ATTEMPTS_AND_POLICIES_LABEL
from apps.accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """The password shows only its hash summary (N1)."""

    list_display = ('username', 'phone', 'phone_status', 'is_active', 'date_joined')
    search_fields = ('username', 'phone')
    ordering = ('username',)
    # What proves an audit or the security of a sign-in is never edited by hand.
    readonly_fields = (
        'uuid',
        'policies_accepted_at',
        'failed_logins',
        'failed_logins_on',
        'last_login',
        'date_joined',
    )
    fieldsets = (
        (None, {'fields': ('username', 'password', 'uuid')}),
        (
            _('Personal info'),
            {'fields': ('first_name', 'last_name', 'email', 'phone', 'phone_status')},
        ),
        (
            ATTEMPTS_AND_POLICIES_LABEL,
            {'fields': ('policies_accepted_at', 'failed_logins', 'failed_logins_on')},
        ),
        (
            _('Permissions'),
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                )
            },
        ),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
