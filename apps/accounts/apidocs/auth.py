from http import HTTPStatus

from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema

from apps.accounts.apidocs.accounts import EXAMPLE_SUPPORT_EMAIL, PERU_NUMBERING
from apps.accounts.constants import (
    IDENTIFIER_REQUIRED,
    INVALID_CREDENTIALS,
    INVALID_CREDENTIALS_CODE,
    LOGIN_ATTEMPTS_EXHAUSTED,
    LOGIN_ATTEMPTS_EXHAUSTED_CODE,
    LOGIN_HOURLY_LIMIT_REACHED,
    LOGIN_HOURLY_LIMIT_REACHED_CODE,
    PHONE_COUNTRY_CODE_MISSING,
    SIGN_IN_PASSWORD_REQUIRED,
    TOKEN_TYPE,
    USERNAME_LEADING_LETTERS_MISSING,
)
from apps.accounts.serializers import (
    SessionLoginInputSerializer,
    SessionLoginOutputSerializer,
    SessionRefreshInputSerializer,
    SessionTokensOutputSerializer,
)
from apps.core.constants import (
    AUTHENTICATION_FAILED_CODE,
    NOT_AUTHENTICATED_CODE,
    RATE_LIMITED_CODE,
    RATE_LIMITED_MESSAGE,
    UNAUTHENTICATED_MESSAGE,
)
from apps.core.schemas import (
    ERROR_CODE_DETAIL,
    INTERNAL_ERROR_DETAIL,
    INTERNAL_ERROR_EXAMPLE,
    VALIDATION_ERROR_DETAIL,
    error_envelope_schema,
    error_example,
    success_envelope_schema,
    success_example,
    validation_example,
)


class SessionJWTScheme(SimpleJWTScheme):
    """Documents the private APIs as JWT Bearer, like simplejwt's own class."""

    target_class = 'apps.accounts.authentication.SessionJWTAuthentication'


SESSION_TOKENS = {
    'access_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.access',
    'refresh_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.refresh',
    'token_type': TOKEN_TYPE,
    'expires_in': 1800,
}
SESSION_ENDED = error_example(
    'Session ended or token not valid',
    HTTPStatus.UNAUTHORIZED,
    UNAUTHENTICATED_MESSAGE,
    {'code': AUTHENTICATION_FAILED_CODE},
)
BASE_LIMIT = error_example(
    'Too many requests',
    HTTPStatus.TOO_MANY_REQUESTS,
    RATE_LIMITED_MESSAGE,
    {'code': RATE_LIMITED_CODE},
)

login_schema = extend_schema(
    summary='Sign in',
    description=(
        'Opens a session on this device with the username or the cellphone (it '
        'starts with "+") and the password; answers the username and JWT tokens. '
        'Public. An account gets 4 failed attempts a day (Peru time); a device, 20 '
        'requests an hour, right or wrong.'
    ),
    request=SessionLoginInputSerializer,
    responses={
        200: success_envelope_schema(
            'SessionStarted', data=SessionLoginOutputSerializer()
        ),
        400: error_envelope_schema('SignInInvalid', detail=VALIDATION_ERROR_DETAIL),
        401: error_envelope_schema('SignInRefused', detail=ERROR_CODE_DETAIL),
        422: error_envelope_schema(
            'SignInIdentifierInvalid', detail=VALIDATION_ERROR_DETAIL
        ),
        429: error_envelope_schema('SignInLimited', detail=ERROR_CODE_DETAIL),
        500: error_envelope_schema('SignInFailed', detail=INTERNAL_ERROR_DETAIL),
    },
    examples=[
        OpenApiExample(
            'With the username',
            value={'identifier': 'rosaquispe2026', 'password': 'Huanta#2026'},
            request_only=True,
        ),
        OpenApiExample(
            'With the cellphone',
            value={'identifier': '+51987654321', 'password': 'Huanta#2026'},
            request_only=True,
        ),
        success_example('Signed in', {'username': 'rosaquispe2026', **SESSION_TOKENS}),
        validation_example(
            'Missing fields',
            {
                'identifier': [IDENTIFIER_REQUIRED],
                'password': [SIGN_IN_PASSWORD_REQUIRED],
            },
        ),
        validation_example(
            'Invalid username',
            {'identifier': [USERNAME_LEADING_LETTERS_MISSING]},
            HTTPStatus.UNPROCESSABLE_ENTITY,
        ),
        validation_example(
            'Cellphone without its country code',
            {'identifier': [PHONE_COUNTRY_CODE_MISSING]},
            HTTPStatus.UNPROCESSABLE_ENTITY,
        ),
        validation_example(
            'Invalid cellphone',
            {'identifier': [PERU_NUMBERING]},
            HTTPStatus.UNPROCESSABLE_ENTITY,
        ),
        error_example(
            'Credentials that do not match',
            HTTPStatus.UNAUTHORIZED,
            INVALID_CREDENTIALS,
            {'code': INVALID_CREDENTIALS_CODE},
        ),
        error_example(
            'No attempts left today',
            HTTPStatus.TOO_MANY_REQUESTS,
            LOGIN_ATTEMPTS_EXHAUSTED.format(support_email=EXAMPLE_SUPPORT_EMAIL),
            {'code': LOGIN_ATTEMPTS_EXHAUSTED_CODE},
        ),
        error_example(
            'Hourly limit of the device',
            HTTPStatus.TOO_MANY_REQUESTS,
            LOGIN_HOURLY_LIMIT_REACHED.format(support_email=EXAMPLE_SUPPORT_EMAIL),
            {'code': LOGIN_HOURLY_LIMIT_REACHED_CODE},
        ),
        INTERNAL_ERROR_EXAMPLE,
    ],
)

refresh_schema = extend_schema(
    summary='Renew the session',
    description=(
        'Exchanges the refresh token for a new pair: the session lives 7 more days '
        'and the previous refresh token stops working. Presenting it again closes the '
        'session. Public: the refresh token is the credential.'
    ),
    request=SessionRefreshInputSerializer,
    responses={
        200: success_envelope_schema(
            'SessionRenewed', data=SessionTokensOutputSerializer()
        ),
        400: error_envelope_schema('RenewalInvalid', detail=VALIDATION_ERROR_DETAIL),
        401: error_envelope_schema('RenewalRefused', detail=ERROR_CODE_DETAIL),
        429: error_envelope_schema('RenewalRateLimited', detail=ERROR_CODE_DETAIL),
        500: error_envelope_schema('RenewalFailed', detail=INTERNAL_ERROR_DETAIL),
    },
    examples=[
        OpenApiExample(
            'Valid request',
            value={'refresh_token': SESSION_TOKENS['refresh_token']},
            request_only=True,
        ),
        success_example('Renewed', SESSION_TOKENS),
        validation_example(
            'Missing refresh token', {'refresh_token': ['Este campo es requerido.']}
        ),
        SESSION_ENDED,
        BASE_LIMIT,
        INTERNAL_ERROR_EXAMPLE,
    ],
)

logout_schema = extend_schema(
    summary='Sign out',
    description=(
        'Closes the session of this device: its access and refresh tokens stop '
        'working at once; the sessions of other devices stay open. Needs the access '
        'token.'
    ),
    request=None,
    responses={
        204: OpenApiResponse(description='The session is closed.'),
        401: error_envelope_schema('SignOutUnauthenticated', detail=ERROR_CODE_DETAIL),
        429: error_envelope_schema('SignOutRateLimited', detail=ERROR_CODE_DETAIL),
        500: error_envelope_schema('SignOutFailed', detail=INTERNAL_ERROR_DETAIL),
    },
    examples=[
        error_example(
            'Without a token',
            HTTPStatus.UNAUTHORIZED,
            UNAUTHENTICATED_MESSAGE,
            {'code': NOT_AUTHENTICATED_CODE},
        ),
        SESSION_ENDED,
        BASE_LIMIT,
        INTERNAL_ERROR_EXAMPLE,
    ],
)
