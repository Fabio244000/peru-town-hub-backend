from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.tokens import Token

from apps.accounts.constants import SESSION_CLAIM
from apps.accounts.models import User
from apps.accounts.selectors import user_of_open_session


class SessionJWTAuthentication(JWTAuthentication):
    """A valid token is not enough: its session must still be open (N2)."""

    def get_user(self, validated_token: Token) -> User:  # type: ignore[override]
        sid = validated_token.get(SESSION_CLAIM)
        user_uuid = validated_token.get(jwt_settings.USER_ID_CLAIM)
        user = None
        if sid and user_uuid:
            user = user_of_open_session(
                sid=sid, user_uuid=user_uuid, now=timezone.now()
            )
        if user is None:
            raise AuthenticationFailed()
        return user
