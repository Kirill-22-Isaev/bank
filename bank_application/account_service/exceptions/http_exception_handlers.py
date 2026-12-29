from fastapi import (
    FastAPI,
    Request,
)
from starlette import status
from starlette.responses import JSONResponse

from account_service.exceptions.exceptions import UserConflict


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(UserConflict)
    async def user_conflict_handler(
        _request: Request,
        exc: UserConflict,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "detail": str(exc),
            },
        )
