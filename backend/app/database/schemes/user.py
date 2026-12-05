from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional

class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    class_id: int = Field(..., ge=1, le=12)
    medium: str = Field(default="Tamil")
class UserLogin(BaseModel):
    email: EmailStr
    password: str
class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    class_id: int
    medium: str
    role: str = "student"
    model_config = ConfigDict(from_attributes=True)