from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, ArticleTopic, Idea, KnowledgeCard, Product
from knowledge_compound_os.schemas import GeneratedKnowledge
from knowledge_compound_os.services.ai_extraction import AIExtractionService
from knowledge_compound_os.services.article_importer import ArticleImporter
from knowledge_compound_os.services.idea_generator import IdeaGenerator
from knowledge_compound_os.services.knowledge_card_generator import KnowledgeCardGenerator
from knowledge_compound_os.services.product_opportunity_generator import ProductOpportunityGenerator
from knowledge_compound_os.services.topic_service import TopicService


@dataclass(slots=True)
class PipelineResult:
    article: Article
    generated: GeneratedKnowledge
    created: bool


class KnowledgePipeline:
    def __init__(
        self,
        importer: ArticleImporter | None = None,
        ai_service: AIExtractionService | None = None,
    ) -> None:
        self.importer = importer or ArticleImporter()
        self.ai_service = ai_service or AIExtractionService()
        self.topic_service = TopicService()
        self.card_generator = KnowledgeCardGenerator()
        self.idea_generator = IdeaGenerator()
        self.product_generator = ProductOpportunityGenerator()

    def import_and_enrich(self, db: Session, url: str) -> PipelineResult:
        import_result = self.importer.import_url(db, url)
        return self._enrich_import_result(db, import_result)

    def import_html_and_enrich(self, db: Session, source_url: str, html: str) -> PipelineResult:
        import_result = self.importer.import_html(db, source_url, html)
        return self._enrich_import_result(db, import_result)

    def import_text_and_enrich(
        self,
        db: Session,
        source_url: str,
        title: str,
        body_text: str,
        author: str | None = None,
        publish_date: date | None = None,
    ) -> PipelineResult:
        import_result = self.importer.import_text(
            db,
            source_url=source_url,
            title=title,
            body_text=body_text,
            author=author,
            publish_date=publish_date,
        )
        return self._enrich_import_result(db, import_result)

    def _enrich_import_result(self, db: Session, import_result) -> PipelineResult:
        article = import_result.article
        self._replace_generated_assets(db, article)

        generated = self.ai_service.extract(article.title, article.clean_text)
        article.summary = generated.summary
        article.keywords = ", ".join(generated.keywords)
        db.commit()
        db.refresh(article)

        self.topic_service.attach_topics(db, article, generated.topic_tags)
        self.card_generator.save(db, article, generated)
        self.idea_generator.save(db, article, generated)
        self.product_generator.save(db, article, generated)
        db.refresh(article)

        return PipelineResult(article=article, generated=generated, created=import_result.created)

    def _replace_generated_assets(self, db: Session, article: Article) -> None:
        db.query(ArticleTopic).filter(ArticleTopic.article_id == article.id).delete()
        db.query(KnowledgeCard).filter(KnowledgeCard.article_id == article.id).delete()
        db.query(Idea).filter(Idea.article_id == article.id).delete()
        db.query(Product).filter(Product.article_id == article.id).delete()
        db.commit()
