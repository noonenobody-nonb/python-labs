from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=40)


class CategoryRead(CategoryCreate):
    id: int = Field(gt=0)


class RecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: int = Field(gt=0)
    status: Literal["new", "in_progress", "done"]
    value: int = Field(ge=0)
    code: str = Field(min_length=3, max_length=40)
    title: str = Field(min_length=3, max_length=120)


class RecordRead(RecordCreate):
    id: int = Field(gt=0)
