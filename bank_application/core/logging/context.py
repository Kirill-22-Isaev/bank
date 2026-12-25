from contextvars import ContextVar, Token
from typing import TypedDict


class LogTokens(TypedDict, total=False):
    request_id: Token[str | None]


request_id_var: ContextVar[str | None] = ContextVar(
    "request_id",
    default=None,
)


def set_log_context(
    request_id: str | None = None,
) -> LogTokens:
    tokens: LogTokens = {}

    if request_id is not None:
        tokens["request_id"] = request_id_var.set(request_id)

    return tokens

def reset_log_context(tokens: LogTokens) -> None:
    if "request_id" in tokens:
        request_id_var.reset(tokens["request_id"])
