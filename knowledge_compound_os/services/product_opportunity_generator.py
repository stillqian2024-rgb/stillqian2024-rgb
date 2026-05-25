from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, Product
from knowledge_compound_os.schemas import GeneratedKnowledge


class ProductOpportunityGenerator:
    def save(self, db: Session, article: Article, generated: GeneratedKnowledge) -> list[Product]:
        products: list[Product] = []
        for item in generated.product_ideas:
            product = Product(
                article_id=article.id,
                name=item.get("name", "Untitled product"),
                audience=item.get("audience", "Unknown audience"),
                problem=item.get("problem", ""),
                format=item.get("format", "unknown"),
                rationale=item.get("rationale", ""),
            )
            db.add(product)
            products.append(product)
        db.commit()
        for product in products:
            db.refresh(product)
        return products

