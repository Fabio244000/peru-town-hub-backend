from django.core.validators import RegexValidator
from rest_framework import serializers

from apps.accounts.constants import (
    FIRST_NAMES_REQUIRED,
    IDENTIFIER_REQUIRED,
    LAST_NAMES_REQUIRED,
    NOT_BLANK_PATTERN,
    PASSWORD_REQUIRED,
    PHONE_REQUIRED,
    POLICIES_NOT_ACCEPTED,
    SIGN_IN_PASSWORD_REQUIRED,
    TOKEN_TYPE,
    USERNAME_REQUIRED,
)
from apps.common.serializers import UtcDateTimeField


class AccountCreateInputSerializer(serializers.Serializer):
    """Types and presence only: the formats are the service's (with their messages)."""

    first_names = serializers.CharField(
        allow_blank=True, error_messages={'required': FIRST_NAMES_REQUIRED}
    )
    last_names = serializers.CharField(
        allow_blank=True, error_messages={'required': LAST_NAMES_REQUIRED}
    )
    username = serializers.CharField(
        allow_blank=True, error_messages={'required': USERNAME_REQUIRED}
    )
    # Not trimmed: a space at either end breaks R3 too.
    password = serializers.CharField(
        allow_blank=True,
        trim_whitespace=False,
        error_messages={'required': PASSWORD_REQUIRED},
    )
    phone_country_code = serializers.CharField()
    phone_number = serializers.CharField(
        allow_blank=True, error_messages={'required': PHONE_REQUIRED}
    )
    policies_accepted = serializers.BooleanField()

    def validate_policies_accepted(self, accepted: bool) -> bool:
        if not accepted:
            raise serializers.ValidationError(POLICIES_NOT_ACCEPTED)
        return accepted


class SessionTokensOutputSerializer(serializers.Serializer):
    """The tokens of a session, under `tokens` of what is serialized."""

    access_token = serializers.CharField(source='tokens.access')
    refresh_token = serializers.CharField(source='tokens.refresh')
    token_type = serializers.SerializerMethodField()
    expires_in = serializers.IntegerField(source='tokens.expires_in')

    def get_token_type(self, session: object) -> str:
        return TOKEN_TYPE


class AccountCreateOutputSerializer(SessionTokensOutputSerializer):
    username = serializers.CharField()
    first_names = serializers.CharField()
    last_names = serializers.CharField()
    phone = serializers.CharField()
    phone_status = serializers.CharField()
    created_at = UtcDateTimeField()


class SessionLoginInputSerializer(serializers.Serializer):
    """Presence only: the format of the identifier is the service's (R2, R3)."""

    identifier = serializers.CharField(
        validators=[RegexValidator(NOT_BLANK_PATTERN)],
        error_messages={'required': IDENTIFIER_REQUIRED, 'blank': IDENTIFIER_REQUIRED},
    )
    # Not trimmed: it is compared as it was written (R4).
    password = serializers.CharField(
        trim_whitespace=False,
        error_messages={
            'required': SIGN_IN_PASSWORD_REQUIRED,
            'blank': SIGN_IN_PASSWORD_REQUIRED,
        },
    )


class SessionLoginOutputSerializer(SessionTokensOutputSerializer):
    username = serializers.CharField()


class SessionRefreshInputSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(
        validators=[RegexValidator(NOT_BLANK_PATTERN)]
    )


class UsernameAvailabilityInputSerializer(serializers.Serializer):
    username = serializers.CharField(
        allow_blank=True, error_messages={'required': USERNAME_REQUIRED}
    )


class UsernameAvailabilityOutputSerializer(serializers.Serializer):
    available = serializers.BooleanField()
