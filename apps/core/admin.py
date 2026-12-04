from django.contrib import admin
from django.forms import ModelForm
from django.http import HttpRequest
from django.utils import timezone

from apps.core.models import Switch


@admin.register(Switch)
class SwitchAdmin(admin.ModelAdmin):
    """Who changed a switch and when stays in the admin's history."""

    list_display = ('name', 'enabled', 'description', 'updated_at')
    ordering = ('name',)

    def get_readonly_fields(
        self, request: HttpRequest, obj: Switch | None = None
    ) -> tuple[str, ...]:
        # Its operation finds it by name: renaming it would turn the operation off.
        if obj is not None:
            return ('name', 'updated_at')
        return ('updated_at',)

    def save_model(
        self, request: HttpRequest, obj: Switch, form: ModelForm, change: bool
    ) -> None:
        obj.updated_at = timezone.now()
        super().save_model(request, obj, form, change)
