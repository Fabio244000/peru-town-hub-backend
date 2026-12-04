from typing import Any

from rest_framework import exceptions
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.core.constants import RATE_LIMITED_CODE
from apps.core.throttles import RateLimited


class ThrottleMessageMixin(APIView):
    """Stops at the first limit reached and answers with that limit's message and code.

    DRF only reports how long to wait, not which limit failed.
    """

    def check_throttles(self, request: Request) -> None:
        for throttle in self.get_throttles():
            if not throttle.allow_request(request, self):
                message = getattr(throttle, 'message', '')
                wait = throttle.wait()
                if not message:
                    raise exceptions.Throttled(wait)
                raise RateLimited(
                    message, wait, getattr(throttle, 'code', RATE_LIMITED_CODE)
                )


class MethodFirstMixin(APIView):
    """A method the view does not declare answers 405 before any credential check.

    DRF authenticates first, so a private API would answer 401 to it.
    """

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        if getattr(self, 'action', None) is None and request.method != 'OPTIONS':
            raise exceptions.MethodNotAllowed(request.method or '')
        super().initial(request, *args, **kwargs)
