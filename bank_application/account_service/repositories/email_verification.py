import uuid

from datetime import (
    datetime,
    timedelta,
    timezone,
)

from sqlalchemy.ext.asyncio import AsyncSession

from account_service.core.config import settings
from account_service.models import EmailVerificationToken


async def create_email_verification_token_repository(
    user_id: uuid.UUID,
    token_hash: str,
    session: AsyncSession,
) -> EmailVerificationToken:
    db_email_verification_token = EmailVerificationToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=datetime.now(tz=timezone.utc)
        + timedelta(seconds=settings.security.email_verification_token_ttl),
    )

    session.add(db_email_verification_token)
    await session.flush()

    return db_email_verification_token
