from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, KnowledgeCard
from knowledge_compound_os.schemas import GeneratedKnowledge


class KnowledgeCardGenerator:
    def save(self, db: Session, article: Article, generated: GeneratedKnowledge) -> list[KnowledgeCard]:
        cards: list[KnowledgeCard] = []
        for item in generated.knowledge_cards:
            card = KnowledgeCard(
                article_id=article.id,
                title=item.get("title", "Untitled card"),
                content=item.get("content", ""),
                card_type=item.get("card_type", "insight"),
                source_quote=item.get("source_quote") or None,
            )
            db.add(card)
            cards.append(card)
        db.commit()
        for card in cards:
            db.refresh(card)
        return cards

