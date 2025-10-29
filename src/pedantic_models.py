from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date


class Job(BaseModel):
    company: str
    title: str
    applied_date: Optional[date]
    status: Optional[str] = "planned"
    tags: List[str] = Field(default_factory=list)
    resume_used: Optional[str] = None
    created_at: Optional[str] = None


class Resume(BaseModel):
    path: str
    template: Optional[str] = None
    generated_at: Optional[str] = None


class Question(BaseModel):
    question: str
    answer: Optional[str] = None
    tags: List[str] = Field(default_factory=list)

