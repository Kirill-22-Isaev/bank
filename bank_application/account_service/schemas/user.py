import uuid
from datetime import (
    date,
    datetime,
)
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)
from pydantic_extra_types.phone_numbers import (
    PhoneNumber,
    PhoneNumberValidator,
)

from account_service.models.users import UserStatus

E164PhoneNumber = Annotated[PhoneNumber, PhoneNumberValidator(number_format="E164")]


class UserBase(BaseModel):
    name: str
    surname: str
    patronymic: str | None = None
    dob: date
    address: str
    email: EmailStr
    phone: E164PhoneNumber

    @field_validator("dob")
    @classmethod
    def dob_validator(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future.")
        return value


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    passport_series: str = Field(min_length=4, max_length=4)
    passport_number: str = Field(min_length=6, max_length=6)


class UserCreateInternal(UserBase):
    hashed_password: str
    passport_series: str
    passport_number: str
    is_email_verified: bool = False
    status: UserStatus = UserStatus.PENDING_VERIFICATION


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_email_verified: bool
    status: UserStatus
    created_at: datetime
