from dataclasses import dataclass
from datetime import date, datetime
from html import escape
from pathlib import Path
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article
from knowledge_compound_os.services.markdown_cleaner import MarkdownCleaner
from knowledge_compound_os.services.article_parser import ArticleParser, ParsedArticle


@dataclass(slots=True)
class ImportResult:
    article: Article
    parsed: ParsedArticle
    created: bool


class WeChatVerificationRequiredError(RuntimeError):
    """Raised when WeChat returns a verification page instead of the article."""


class ArticleImporter:
    """Manual single-article importer for owned articles."""

    def __init__(self, parser: ArticleParser | None = None, timeout_seconds: float = 20.0) -> None:
        self.parser = parser or ArticleParser()
        self.cleaner = MarkdownCleaner()
        self.timeout_seconds = timeout_seconds

    def fetch_html(self, url: str) -> str:
        headers = {
            "User-Agent": "KnowledgeCompoundOS/0.1 manual single-article importer",
            "Accept": "text/html,application/xhtml+xml",
        }
        try:
            with httpx.Client(follow_redirects=True, timeout=self.timeout_seconds, headers=headers) as client:
                response = client.get(url)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Failed to fetch article URL: {exc}") from exc
        return response.text

    def import_url(self, db: Session, url: str) -> ImportResult:
        html = self.fetch_html(url)
        if self._is_wechat_verification_page(html):
            snapshot_path = self._save_failed_import_snapshot(url, html)
            raise WeChatVerificationRequiredError(
                "WeChat returned an environment verification page instead of the article. "
                "This app will not bypass verification or anti-bot protection. "
                f"Failed HTML snapshot saved to {snapshot_path}"
            )
        try:
            parsed = self.parser.parse(html, url)
        except ValueError as exc:
            snapshot_path = self._save_failed_import_snapshot(url, html)
            raise ValueError(f"{exc} Failed HTML snapshot saved to {snapshot_path}") from exc
        return self.save_parsed(db, parsed)

    def import_html(self, db: Session, source_url: str, html: str) -> ImportResult:
        if self._is_wechat_verification_page(html):
            raise WeChatVerificationRequiredError(
                "The pasted HTML is a WeChat verification page, not the article page."
            )
        parsed = self.parser.parse(html, source_url)
        return self.save_parsed(db, parsed)

    def import_text(
        self,
        db: Session,
        source_url: str,
        title: str,
        body_text: str,
        author: str | None = None,
        publish_date: date | None = None,
    ) -> ImportResult:
        if not title.strip():
            raise ValueError("Article title is required for manual text import.")
        if not body_text.strip():
            raise ValueError("Article body text is required for manual text import.")

        markdown = f"# {title.strip()}\n\n{body_text.strip()}\n"
        raw_html = self._manual_text_to_html(title, body_text)
        parsed = ParsedArticle(
            source_url=source_url,
            title=title.strip(),
            author=author.strip() if author else None,
            publish_date=publish_date,
            raw_html=raw_html,
            clean_text=self.cleaner._normalize_text(body_text),
            markdown=markdown,
            image_urls=[],
        )
        return self.save_parsed(db, parsed)

    def save_parsed(self, db: Session, parsed: ParsedArticle) -> ImportResult:
        existing = db.query(Article).filter(Article.source_url == parsed.source_url).one_or_none()
        if existing:
            existing.title = parsed.title
            existing.author = parsed.author
            existing.publish_date = parsed.publish_date
            existing.raw_html = parsed.raw_html
            existing.clean_text = parsed.clean_text
            existing.markdown = parsed.markdown
            db.commit()
            db.refresh(existing)
            return ImportResult(article=existing, parsed=parsed, created=False)

        article = Article(
            source_url=parsed.source_url,
            title=parsed.title,
            author=parsed.author,
            publish_date=parsed.publish_date,
            raw_html=parsed.raw_html,
            clean_text=parsed.clean_text,
            markdown=parsed.markdown,
        )
        db.add(article)
        db.commit()
        db.refresh(article)
        return ImportResult(article=article, parsed=parsed, created=True)

    def _save_failed_import_snapshot(self, url: str, html: str) -> Path:
        snapshot_dir = Path("data/failed_imports")
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        host = urlparse(url).netloc.replace(":", "_") or "article"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = snapshot_dir / f"{timestamp}_{host}.html"
        path.write_text(html, encoding="utf-8")
        return path

    def _is_wechat_verification_page(self, html: str) -> bool:
        markers = [
            "当前环境异常，完成验证后即可继续访问",
            "secitptpage/verify",
            "TCaptcha.js",
            "id=\"js_verify\"",
        ]
        return any(marker in html for marker in markers)

    def _manual_text_to_html(self, title: str, body_text: str) -> str:
        paragraphs = "\n".join(
            f"<p>{escape(line.strip())}</p>" for line in body_text.splitlines() if line.strip()
        )
        return f"<article><h1>{escape(title.strip())}</h1>{paragraphs}</article>"
