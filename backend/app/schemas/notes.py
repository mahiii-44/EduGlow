
from pydantic import BaseModel, Field
from typing import Literal


class NotesRequest(BaseModel):

    class_id: int = Field(..., ge=1, le=12)

    subject: str = Field(
        ...,
        min_length=2,
        max_length=100
    )

    chapter: str = Field(
        ...,
        min_length=2,
        max_length=150
    )

    chapter_number: int = Field(
        ...,
        ge=1,
        le=50
    )

    medium: Literal[
        "Tamil",
        "English"
    ] = "Tamil"

    language: Literal[
        "Tamil",
        "English",
        "Tanglish"
    ] = "Tamil"

    note_type: Literal[
        "Simple Notes",
        "Detailed Notes",
        "Important Definitions",
        "2 Mark Answers",
        "5 Mark Answers",
        "10 Mark Answers",
        "Revision Notes"
    ] = "Simple Notes"


class NotesResponse(BaseModel):

    title: str
    content: str
    class_id: int
    subject: str
    chapter: str
    chapter_number: int
    medium: str
    language: str
    note_type: str
