from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, Idea
from knowledge_compound_os.schemas import GeneratedKnowledge


class IdeaGenerator:
    def save(self, db: Session, article: Article, generated: GeneratedKnowledge) -> list[Idea]:
        ideas: list[Idea] = []
        for item in generated.article_ideas:
            idea = Idea(
                article_id=article.id,
                title=item.get("title", "Untitled idea"),
                description=item.get("description", ""),
                idea_type="article",
            )
            db.add(idea)
            ideas.append(idea)
        db.commit()
        for idea in ideas:
            db.refresh(idea)
        return ideas

