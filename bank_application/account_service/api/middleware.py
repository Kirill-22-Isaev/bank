import re
import uuid
from collections.abc import (
    Awaitable,
    Callable,
)
from typing import (
    Any,
)

from core.logging.context import (
    reset_log_context,
    set_log_context,
)

REQUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")

ASGIApp = Callable[..., Awaitable[None]]


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[..., Awaitable[Any]],
        send: Callable[..., Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        incoming_request_id: bytes | None = headers.get(b"x-request-id")

        if incoming_request_id is not None:
            candidate = incoming_request_id.decode(
                "ascii",
                errors="ignore",
            )
        else:
            candidate = ""

        request_id = (
            candidate if REQUEST_ID_PATTERN.fullmatch(candidate) else uuid.uuid4().hex
        )

        tokens = set_log_context(request_id=request_id)

        async def send_with_request_id(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                response_headers = [
                    (key, value)
                    for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]

                response_headers.append((b"x-request-id", request_id.encode("ascii")))

                message["headers"] = response_headers

            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            reset_log_context(tokens=tokens)
