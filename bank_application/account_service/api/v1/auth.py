import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Header, status

from account_service.dependencies.db import SessionDep
from account_service.schemas.user import UserCreate, UserRead
from account_service.services.user import create_user_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/register",
    summary="Register a new user",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user: UserCreate,
    session: SessionDep,
    correlation_id: Annotated[
        uuid.UUID | None,
        Header(alias="X-Correlation-ID"),
    ] = None,
) -> UserRead:
    if correlation_id is None:
        correlation_id = uuid.uuid4()

    logger.info("Registering new user")

    created_user = await create_user_service(
        user=user,
        correlation_id=correlation_id,
        session=session,
    )

    logger.info(
        "User registration completed. user_id=%s",
        created_user.id,
    )

    return created_user
