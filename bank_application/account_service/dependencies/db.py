from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from account_service.core.db import db_helper

SessionDep = Annotated[AsyncSession, Depends(db_helper.get_session)]
