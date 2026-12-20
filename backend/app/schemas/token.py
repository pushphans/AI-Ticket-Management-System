from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserRead, validate_password_policy


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    def __init__(self, **data):
        super().__init__(**data)
        validate_password_policy(self.password)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)

    def __init__(self, **data):
        super().__init__(**data)
        validate_password_policy(self.new_password)
