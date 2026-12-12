from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Status(str, Enum):
    open = "open"
    in_progress = "in_progress"
    done = "done"


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: str = ""
    priority: Priority = Priority.medium

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, title: str) -> str:
        if not title.strip():
            raise ValueError("title must not be empty")
        return title.strip()


class TicketUpdate(BaseModel):
    status: Optional[Status] = None
    priority: Optional[Priority] = None


class Ticket(BaseModel):
    id: int
    title: str
    description: str
    priority: Priority
    status: Status
    created_at: str
