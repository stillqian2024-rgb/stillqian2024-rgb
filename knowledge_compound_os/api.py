from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from knowledge_compound_os.database import get_session, init_db
from knowledge_compound_os.models import Article, Idea, KnowledgeCard, Product
from knowledge_compound_os.schemas import ArticleImportRequest, ArticleRead
from knowledge_compound_os.services.pipeline import KnowledgePipeline

app = FastAPI(title="Knowledge Compound OS", version="0.1.0")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/articles/import", response_model=ArticleRead)
def import_article(payload: ArticleImportRequest, db: Session = Depends(get_session)) -> Article:
    try:
        result = KnowledgePipeline().import_and_enrich(db, str(payload.url))
        return result.article
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/articles", response_model=list[ArticleRead])
def list_articles(db: Session = Depends(get_session)) -> list[Article]:
    return db.query(Article).order_by(Article.created_at.desc()).all()


@app.get("/knowledge-cards")
def list_cards(db: Session = Depends(get_session)) -> list[dict[str, object]]:
    cards = db.query(KnowledgeCard).order_by(KnowledgeCard.created_at.desc()).all()
    return [
        {
            "id": card.id,
            "title": card.title,
            "content": card.content,
            "card_type": card.card_type,
            "article_id": card.article_id,
        }
        for card in cards
    ]


@app.get("/ideas")
def list_ideas(db: Session = Depends(get_session)) -> list[dict[str, object]]:
    ideas = db.query(Idea).order_by(Idea.created_at.desc()).all()
    return [
        {
            "id": idea.id,
            "title": idea.title,
            "description": idea.description,
            "status": idea.status,
            "article_id": idea.article_id,
        }
        for idea in ideas
    ]


@app.get("/products")
def list_products(db: Session = Depends(get_session)) -> list[dict[str, object]]:
    products = db.query(Product).order_by(Product.created_at.desc()).all()
    return [
        {
            "id": product.id,
            "name": product.name,
            "audience": product.audience,
            "problem": product.problem,
            "format": product.format,
            "rationale": product.rationale,
            "article_id": product.article_id,
        }
        for product in products
    ]

