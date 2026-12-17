"""What the API receives and returns."""

from pydantic import BaseModel, Field

from app.services.citations import Reference
from app.services.judge import Evaluation


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Answer(BaseModel):
    answer: str
    references: list[Reference]
    searches: list[str]
    strategy: str | None = None
    evaluation: Evaluation | None = None
    regenerations: int = 0
