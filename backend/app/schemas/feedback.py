
from pydantic import BaseModel, Field
from typing import Literal, Optional


class FeedbackCreate(BaseModel):
    category: Literal[
        "Suggestion",
        "Complaint",
        "Bug Report",
        "Other"
    ] = "Other"

    message: str = Field(
        ...,
        min_length=5,
        max_length=2000
    )

    rating: Optional[int] = Field(
        default=None,
        ge=1,
        le=5
    )


class FeedbackStatusUpdate(BaseModel):
    status: Literal[
        "Pending",
        "Reviewed",
        "Resolved"
    ]
