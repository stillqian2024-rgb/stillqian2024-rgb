# Knowledge Compound OS

Knowledge Compound OS is a Python MVP for turning your own WeChat Official Account articles into a reusable personal knowledge asset library.

It is intentionally built around manual, single-article imports. It does not include high-frequency crawling, bulk scraping, anti-bot bypassing, or account automation.

## What It Does

- Paste one of your own WeChat article URLs into a Streamlit dashboard.
- Fetch the page once and extract title, author, publish date when available, article body, Markdown, clean text, and image URLs.
- Store raw HTML, clean text, Markdown, and structured records in SQLite via SQLAlchemy.
- Generate summaries, keywords, topic tags, knowledge cards, future article ideas, and product opportunities.
- Browse articles, cards, ideas, products, topics, and weekly reviews.
- Export selected cards and ideas as Markdown.

## Stack

- Python 3.11+
- FastAPI
- Streamlit
- SQLite
- SQLAlchemy
- BeautifulSoup + markdownify
- OpenAI API, optional. A deterministic local fallback is used when no API key is set.

## Project Structure

```text
knowledge_compound_os/
  api.py
  config.py
  database.py
  models.py
  schemas.py
  services/
    ai_extraction.py
    article_importer.py
    article_parser.py
    exporter.py
    idea_generator.py
    knowledge_card_generator.py
    markdown_cleaner.py
    pipeline.py
    product_opportunity_generator.py
    topic_service.py
    weekly_review_generator.py
app.py
tests/
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Optional: edit `.env` and set `OPENAI_API_KEY` to use LLM extraction. Without it, the app still runs with a local heuristic generator.

## Run Streamlit

```bash
streamlit run app.py
```

Open the local URL Streamlit prints, usually `http://localhost:8501`.

### WeChat Verification Pages

WeChat may return an environment verification page instead of the article HTML when a server-side request opens an article URL. Knowledge Compound OS detects that condition and stops. It does not bypass verification, automate CAPTCHA, or work around anti-bot protection.

When this happens, use the dashboard's `Manual HTML` mode:

1. Open your own article in a normal browser or WeChat environment.
2. Complete any verification yourself.
3. Copy or save the resulting article page HTML.
4. Paste that HTML into `Manual HTML` mode, keep the original article URL in the URL field, and import.

## Run FastAPI

```bash
uvicorn knowledge_compound_os.api:app --reload
```

Then visit `http://localhost:8000/docs`.

## Import Policy

This project is designed only for importing and analyzing your own articles. The importer performs a single manual HTTP request for the URL you paste. Do not use it to crawl, mirror, bypass access controls, or collect content that you do not own or have permission to process.

## Tests

```bash
pytest
```

The current tests cover article parsing and database insert/update behavior.

## Future Upgrade Path

The persistence layer is isolated behind SQLAlchemy sessions and models. To move toward PostgreSQL and pgvector later:

- Change `DATABASE_URL` to PostgreSQL.
- Add Alembic migrations.
- Add embedding columns or a separate vector table for articles/cards.
- Replace keyword/topic matching with vector search-backed retrieval.
