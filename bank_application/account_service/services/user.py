import asyncio
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from account_service.core.security import (
    generate_email_verification_token,
    hash_password,
    hash_token,
)
from account_service.exceptions.exceptions import (
    PassportAlreadyExists,
    PhoneAlreadyExists,
    UserAlreadyExist,
)
from account_service.repositories.email_verification import (
    create_email_verification_token_repository,
)
from account_service.repositories.outbox_event import create_outbox_event_repository
from account_service.repositories.user import (
    create_user_repository,
    get_user_by_email,
)
from account_service.schemas.user import (
    UserCreate,
    UserCreateInternal,
    UserRead,
)


async def create_user_service(
    user: UserCreate,
    session: AsyncSession,
    correlation_id: uuid.UUID,
) -> UserRead:
    try:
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

    except IntegrityError as exc:
        original_error = exc.orig
        driver_error = getattr(original_error, "__cause__", None)

        constraint_name = getattr(original_error, "constraint_name", None) or getattr(
            driver_error, "constraint_name", None
        )

        if constraint_name == "uq_users_email_lower":
            raise UserAlreadyExist() from exc

        if constraint_name == "uq_users_phone":
            raise PhoneAlreadyExists() from exc

        if constraint_name == "uq_users_passport_series_passport_number":
            raise PassportAlreadyExists() from exc

        raise
