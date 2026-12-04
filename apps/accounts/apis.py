from http import HTTPStatus
from typing import cast

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle
from rest_framework_simplejwt.tokens import Token

from apps.accounts.apidocs.accounts import (
    account_create_schema,
    username_availability_schema,
)
from apps.accounts.apidocs.auth import login_schema, logout_schema, refresh_schema
from apps.accounts.constants import SESSION_CLAIM
from apps.accounts.dtos import NewAccount
from apps.accounts.selectors import username_is_available
from apps.accounts.serializers import (
    AccountCreateInputSerializer,
    AccountCreateOutputSerializer,
    SessionLoginInputSerializer,
    SessionLoginOutputSerializer,
    SessionRefreshInputSerializer,
    SessionTokensOutputSerializer,
    UsernameAvailabilityInputSerializer,
    UsernameAvailabilityOutputSerializer,
)
from apps.accounts.services.registration import AccountRegistrationService
from apps.accounts.services.sessions import SessionService
from apps.accounts.services.sign_in import SignInService
from apps.accounts.throttles import (
    LoginHourlyThrottle,
    SignupHourlyThrottle,
    SignupMonthlyThrottle,
    UsernameCheckThrottle,
)
from apps.core.mixins import MethodFirstMixin, ThrottleMessageMixin
from apps.core.responses import SuccessResponse

# Each action's own limits replace the base ones; only signing up counts for R8.
ACTION_THROTTLES: dict[str, tuple[type[BaseThrottle], ...]] = {
    'create': (SignupHourlyThrottle, SignupMonthlyThrottle),
    'username_availability': (UsernameCheckThrottle,),
}


class AccountViewSet(ThrottleMessageMixin, viewsets.ViewSet):
    """The person's account: signing up and checking a username. Both are public."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get_throttles(self) -> list[BaseThrottle]:
        throttles = ACTION_THROTTLES.get(self.action or '')
        if throttles is None:
            return super().get_throttles()
        return [throttle() for throttle in throttles]

    @account_create_schema
    def create(self, request: Request) -> SuccessResponse:
        serializer = AccountCreateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = dict(serializer.validated_data)
        values.pop('policies_accepted')  # accepted by signing up (R6)
        registered = AccountRegistrationService().register(account=NewAccount(**values))
        return SuccessResponse(
            AccountCreateOutputSerializer(registered).data, status=HTTPStatus.CREATED
        )

    @username_availability_schema
    @action(detail=False, methods=['get'], url_path='username-availability')
    def username_availability(self, request: Request) -> SuccessResponse:
        serializer = UsernameAvailabilityInputSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        available = username_is_available(
            username=serializer.validated_data['username']
        )
        return SuccessResponse(
            UsernameAvailabilityOutputSerializer({'available': available}).data
        )


class AuthViewSet(MethodFirstMixin, ThrottleMessageMixin, viewsets.ViewSet):
    """The session of a device: sign in, renew it and close it. JSON only."""

    parser_classes = [JSONParser]

    # Public: a token in the header, even an expired one, never stops them.
    @login_schema
    @action(
        detail=False,
        methods=['post'],
        authentication_classes=[],
        permission_classes=[AllowAny],
        throttle_classes=[LoginHourlyThrottle],
    )
    def login(self, request: Request) -> SuccessResponse:
        serializer = SessionLoginInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username, tokens = SignInService().sign_in(**serializer.validated_data)
        return SuccessResponse(
            SessionLoginOutputSerializer({'username': username, 'tokens': tokens}).data
        )

    @refresh_schema
    @action(
        detail=False,
        methods=['post'],
        authentication_classes=[],
        permission_classes=[AllowAny],
    )
    def refresh(self, request: Request) -> SuccessResponse:
        serializer = SessionRefreshInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = SessionService().refresh(
            refresh_token=serializer.validated_data['refresh_token']
        )
        return SuccessResponse(SessionTokensOutputSerializer({'tokens': tokens}).data)

    @logout_schema
    @action(detail=False, methods=['post'])
    def logout(self, request: Request) -> Response:
        # The stubs type `auth` as DRF's own token; here it is always a JWT.
        access = cast(Token, request.auth)
        SessionService().close(sid=access[SESSION_CLAIM])
        return Response(status=HTTPStatus.NO_CONTENT)
