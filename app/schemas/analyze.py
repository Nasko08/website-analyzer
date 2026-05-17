from pydantic import BaseModel, HttpUrl, field_validator


class AnalyzeRequest(BaseModel):
    url: HttpUrl

    @field_validator("url", mode="before")
    @classmethod
    def normalize_url(cls, v: str) -> str:
        url = str(v).strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url


class AnalyzeResponse(BaseModel):
    summary: str
    technologies: list[str]
    seo_suggestions: list[str]
    outreach_ideas: list[str]
