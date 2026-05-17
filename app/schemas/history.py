from datetime import datetime

from pydantic import BaseModel


class AnalysisRecord(BaseModel):
    id: int
    url: str
    summary: str
    technologies: list[str]
    seo_suggestions: list[str]
    outreach_ideas: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class HistoryResponse(BaseModel):
    items: list[AnalysisRecord]
    total: int
    page: int
    page_size: int
    pages: int
