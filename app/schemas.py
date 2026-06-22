from typing import List, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int = 5
    language: Optional[str] = "ua"
    model_name: Optional[str] = None
    telegram_user_id: int
    telegram_username: Optional[str] = None
    first_name: Optional[str] = None


class RetrievedContext(BaseModel):
    score: float
    number: Optional[str] = None
    title: Optional[str] = None
    heading_text: Optional[str] = None
    page_url: Optional[str] = None
    anchor: Optional[str] = None
    text: str
    language: Optional[str] = None
    has_code: Optional[bool] = None


class AskResponse(BaseModel):
    question: str
    answer: str
    contexts: List[RetrievedContext]