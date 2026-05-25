from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from knowledge_compound_os.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Article(TimestampMixin, Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_url: Mapped[str] = mapped_column(String(1024), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(500))
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    raw_html: Mapped[str] = mapped_column(Text)
    clean_text: Mapped[str] = mapped_column(Text)
    markdown: Mapped[str] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)

    topics: Mapped[list["ArticleTopic"]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )
    cards: Mapped[list["KnowledgeCard"]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )
    ideas: Mapped[list["Idea"]] = relationship(back_populates="article", cascade="all, delete-orphan")
    products: Mapped[list["Product"]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )


class Topic(TimestampMixin, Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    articles: Mapped[list["ArticleTopic"]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )


class ArticleTopic(Base):
    __tablename__ = "article_topics"
    __table_args__ = (UniqueConstraint("article_id", "topic_id", name="uq_article_topic"),)

    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"), primary_key=True)

    article: Mapped[Article] = relationship(back_populates="topics")
    topic: Mapped[Topic] = relationship(back_populates="articles")


class KnowledgeCard(TimestampMixin, Base):
    __tablename__ = "knowledge_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    card_type: Mapped[str] = mapped_column(String(80), default="insight")
    source_quote: Mapped[str | None] = mapped_column(Text, nullable=True)

    article: Mapped[Article | None] = relationship(back_populates="cards")


class Idea(TimestampMixin, Base):
    __tablename__ = "ideas"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(80), default="new")
    idea_type: Mapped[str] = mapped_column(String(80), default="article")

    article: Mapped[Article | None] = relationship(back_populates="ideas")


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(255))
    audience: Mapped[str] = mapped_column(String(255))
    problem: Mapped[str] = mapped_column(Text)
    format: Mapped[str] = mapped_column(String(120), default="unknown")
    rationale: Mapped[str] = mapped_column(Text)

    article: Mapped[Article | None] = relationship(back_populates="products")


class WeeklyReview(TimestampMixin, Base):
    __tablename__ = "weekly_reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    week_start: Mapped[date] = mapped_column(Date, index=True)
    week_end: Mapped[date] = mapped_column(Date, index=True)
    summary: Mapped[str] = mapped_column(Text)
    themes: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_actions: Mapped[str | None] = mapped_column(Text, nullable=True)

