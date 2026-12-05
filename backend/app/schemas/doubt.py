
from pydantic import BaseModel, Field
from typing import Literal, Optional


class DoubtRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    class_id: int = Field(..., ge=1, le=12)
    subject: str = Field(..., min_length=2, max_length=100)
    language: Literal["Tamil", "English", "Tanglish"] = "Tamil"
    conversation_id: Optional[str] = None


class DoubtResponse(BaseModel):
    question: str
    answer: str
    class_id: int
    subject: str
    language: str
    conversation_id: Optional[str] = None
