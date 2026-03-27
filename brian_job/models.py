import hashlib
from datetime import datetime

from pydantic import BaseModel, Field


class Job(BaseModel):
    id: str = ""
    title: str
    company: str
    location: str
    url: str
    source: str
    description: str
    date_posted: str | None = None
    remote: bool = False
    scraped_at: datetime = Field(default_factory=datetime.now)

    def model_post_init(self, __context):
        if not self.id:
            raw = f"{self.title}|{self.company}|{self.source}"
            self.id = hashlib.sha256(raw.lower().encode()).hexdigest()[:16]


class ScoredJob(BaseModel):
    job: Job
    score: float
    score_reasons: list[str] = Field(default_factory=list)


class CoverLetterResult(BaseModel):
    job: ScoredJob
    cover_letter: str
    generated_at: datetime = Field(default_factory=datetime.now)
