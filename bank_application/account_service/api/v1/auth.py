from fastapi import APIRouter, status
from sqlalchemy.ext.asyncio import AsyncSession

from account_service.schemas.user import UserRead, UserCreate

router = APIRouter()


@router.post(
    "/register",
    summary="Register a new user",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user: UserCreate,
    session: AsyncSession,
):
    pass
