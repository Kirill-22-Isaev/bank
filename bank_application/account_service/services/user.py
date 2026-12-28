import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from account_service.core.security import (
    hash_password,
    generate_email_verification_token,
    hash_token,
)
from account_service.exceptions.exceptions import UserAlreadyExist
from account_service.repositories.email_verification import (
    create_email_verification_token_repository,
)
from account_service.repositories.outbox_event import create_outbox_event_repository
from account_service.repositories.user import (
    get_user_by_email,
    create_user_repository,
)
from account_service.schemas.user import (
    UserCreate,
    UserRead,
    UserCreateInternal,
)


async def create_user_service(
    user: UserCreate,
    session: AsyncSession,
    correlation_id: uuid.UUID | None = None,
) -> UserRead:
    async with session.begin():
        existing_user = await get_user_by_email(
            email=user.email,
            session=session,
        )

        if existing_user is not None:
            raise UserAlreadyExist()

        hashed_password = await asyncio.to_thread(
            hash_password,
            user.password,
        )

        user_data = UserCreateInternal(
            **user.model_dump(exclude={"password"}),
            hashed_password=hashed_password,
        )

        created_user = await create_user_repository(
            user=user_data,
            session=session,
        )

        raw_email_verification_token = generate_email_verification_token()
        hashed_token = hash_token(raw_email_verification_token)

        await create_email_verification_token_repository(
            user_id=created_user.id,
            token_hash=hashed_token,
            session=session,
        )

        if correlation_id is None:
            correlation_id = uuid.uuid4()

        await create_outbox_event_repository(
            aggregate_id=created_user.id,
            correlation_id=correlation_id,
            event_type="user.email_verification_requested",
            payload={
                "user_id": created_user.id.__str__(),
                "email": str(created_user.email),
                "verification_token": raw_email_verification_token,
            },
            session=session,
        )

        return UserRead.model_validate(created_user)
