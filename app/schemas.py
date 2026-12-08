from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TranscriptionCreate(BaseModel):
    text: str = Field(min_length=1)
    language: Optional[str] = None
    duration_seconds: Optional[float] = None


class TranscriptionUpdate(BaseModel):
    text: Optional[str] = Field(default=None, min_length=1)
    language: Optional[str] = None


class TranscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    language: Optional[str]
    duration_seconds: Optional[float]
    source: str
    created_at: datetime
    updated_at: datetime


class TranscriptionList(BaseModel):
    items: List[TranscriptionOut]
    total: int
