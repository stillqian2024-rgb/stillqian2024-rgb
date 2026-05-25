from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ArticleImportRequest(BaseModel):
    url: HttpUrl


class ArticleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_url: str
    title: str
    author: str | None
    publish_date: date | None
    summary: str | None
    keywords: str | None
    created_at: datetime


class GeneratedKnowledge(BaseModel):
    summary: str = ""
    keywords: list[str] = Field(default_factory=list)
    topic_tags: list[str] = Field(default_factory=list)
    knowledge_cards: list[dict[str, str]] = Field(default_factory=list)
    article_ideas: list[dict[str, str]] = Field(default_factory=list)
    product_ideas: list[dict[str, str]] = Field(default_factory=list)

