from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, Idea, KnowledgeCard, Product, WeeklyReview


class WeeklyReviewGenerator:
    def generate(self, db: Session, week_start: date | None = None) -> WeeklyReview:
        start = week_start or self._current_week_start()
        end = start + timedelta(days=6)
        start_dt = datetime.combine(start, time.min)
        end_dt = datetime.combine(end + timedelta(days=1), time.min)

        articles = db.query(Article).filter(Article.created_at >= start_dt, Article.created_at < end_dt).all()
        cards = db.query(KnowledgeCard).filter(KnowledgeCard.created_at >= start_dt, KnowledgeCard.created_at < end_dt).all()
        ideas = db.query(Idea).filter(Idea.created_at >= start_dt, Idea.created_at < end_dt).all()
        products = db.query(Product).filter(Product.created_at >= start_dt, Product.created_at < end_dt).all()

        summary = (
            f"Imported {len(articles)} articles, created {len(cards)} knowledge cards, "
            f"{len(ideas)} article ideas, and {len(products)} product opportunities."
        )
        themes = ", ".join(article.title for article in articles[:10]) or "No article themes yet."
        next_actions = "Review new cards, select promising ideas, and package one product experiment."

        review = WeeklyReview(
            week_start=start,
            week_end=end,
            summary=summary,
            themes=themes,
            next_actions=next_actions,
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return review

    def _current_week_start(self) -> date:
        today = date.today()
        return today - timedelta(days=today.weekday())
