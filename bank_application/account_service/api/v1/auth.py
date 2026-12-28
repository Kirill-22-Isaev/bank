import logging

from fastapi import APIRouter, status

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
) -> UserRead:
    logger.info("Registering new user")

    created_user = await create_user_service(
        user=user,
        session=session,
    )

    logger.info(
        "User registration completed. user_id=%s",
        created_user.id,
    )

    return created_user
