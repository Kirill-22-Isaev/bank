from sqlalchemy import (
    select,
    func,
)
from sqlalchemy.ext.asyncio import AsyncSession

from account_service.models import User
from account_service.schemas.user import UserCreateInternal


async def create_user_repository(
    user: UserCreateInternal,
    session: AsyncSession,
) -> User:
    db_user = User(**user.model_dump())

    session.add(db_user)
    await session.flush()

    return db_user


async def get_user_by_email(
    email: str,
    session: AsyncSession,
) -> User | None:
    stmt = select(User).where(func.lower(User.email) == email.lower())

    user = await session.execute(stmt)

    return user.scalar_one_or_none()
