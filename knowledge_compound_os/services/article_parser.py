import ast
import html as html_lib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from knowledge_compound_os.services.markdown_cleaner import MarkdownCleaner


@dataclass(slots=True)
class ParsedArticle:
    source_url: str
    title: str
    author: str | None
    publish_date: date | None
    raw_html: str
    clean_text: str
    markdown: str
    image_urls: list[str] = field(default_factory=list)


class ArticleParser:
    """Extract article metadata and body from a WeChat-like article page."""

    def __init__(self, cleaner: MarkdownCleaner | None = None) -> None:
        self.cleaner = cleaner or MarkdownCleaner()

    def parse(self, html: str, source_url: str) -> ParsedArticle:
        if not html.strip():
            raise ValueError("Cannot parse an empty HTML document.")

        soup = BeautifulSoup(html, "html.parser")
        title = self._extract_title(soup, html)
        author = self._extract_author(soup, html)
        publish_date = self._extract_publish_date(soup, html)
        body_node = self._extract_body_node(soup)

        body_html = str(body_node)
        image_urls = self._extract_image_urls(body_node, source_url)

        return ParsedArticle(
            source_url=source_url,
            title=title,
            author=author,
            publish_date=publish_date,
            raw_html=html,
            clean_text=self.cleaner.html_to_clean_text(body_html),
            markdown=self.cleaner.html_to_markdown(body_html),
            image_urls=image_urls,
        )

    def _extract_title(self, soup: BeautifulSoup, raw_html: str) -> str:
        selectors = [
            ("h1", {"id": "activity-name"}),
            ("h1", {"class": re.compile(r"\brich_media_title\b")}),
            ("meta", {"property": "og:title"}),
            ("meta", {"name": "twitter:title"}),
            ("meta", {"itemprop": "headline"}),
            ("meta", {"name": "description"}),
        ]
        for tag, attrs in selectors:
            node = soup.find(tag, attrs=attrs)
            if not node:
                continue
            value = node.get("content") if node.name == "meta" else node.get_text(" ", strip=True)
            title = self._clean_title(value)
            if title:
                return title

        for variable_name in ("msg_title", "ori_title", "title", "headline"):
            title = self._clean_title(self._extract_js_string(raw_html, variable_name))
            if title:
                return title

        for key in ("msg_title", "ori_title", "title", "headline"):
            title = self._clean_title(self._extract_jsonish_string(raw_html, key))
            if title:
                return title

        if soup.title and soup.title.string:
            title = self._clean_title(soup.title.string)
            if title:
                return title
        raise ValueError("Article title was not found.")

    def _extract_author(self, soup: BeautifulSoup, raw_html: str) -> str | None:
        selectors = [
            ("a", {"id": "js_name"}),
            ("span", {"id": "profileBt"}),
            ("meta", {"name": "author"}),
            ("meta", {"property": "article:author"}),
        ]
        for tag, attrs in selectors:
            node = soup.find(tag, attrs=attrs)
            if not node:
                continue
            value = node.get("content") if node.name == "meta" else node.get_text(" ", strip=True)
            if value:
                return value.strip()
        for variable_name in ("nickname", "user_name", "author"):
            value = self._extract_js_string(raw_html, variable_name)
            if value:
                return value.strip()
        for key in ("nickname", "user_name", "author"):
            value = self._extract_jsonish_string(raw_html, key)
            if value:
                return value.strip()
        return None

    def _extract_publish_date(self, soup: BeautifulSoup, raw_html: str) -> date | None:
        candidates: list[str] = []
        for attrs in [
            {"id": "publish_time"},
            {"property": "article:published_time"},
            {"name": "publish_date"},
            {"name": "date"},
        ]:
            node = soup.find(attrs=attrs)
            if node:
                candidates.append(node.get("content") or node.get_text(" ", strip=True))

        for candidate in candidates:
            parsed = self._parse_date(candidate)
            if parsed:
                return parsed

        timestamp = self._extract_js_number(raw_html, "ct")
        if timestamp is None:
            timestamp = self._extract_jsonish_number(raw_html, "ct")
        if timestamp:
            try:
                return datetime.fromtimestamp(timestamp).date()
            except (OSError, OverflowError, ValueError):
                return None
        return None

    def _parse_date(self, value: str) -> date | None:
        cleaned = value.strip().replace("年", "-").replace("月", "-").replace("日", "")
        cleaned = cleaned.replace("/", "-")
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(cleaned[:25], fmt).date()
            except ValueError:
                continue
        return None

    def _extract_body_node(self, soup: BeautifulSoup):
        for selector in ("#js_content", "article", ".rich_media_content", "main"):
            node = soup.select_one(selector)
            if node:
                return node
        if soup.body:
            return soup.body
        raise ValueError("Article body was not found.")

    def _extract_image_urls(self, body_node, source_url: str) -> list[str]:
        urls: list[str] = []
        for image in body_node.find_all("img"):
            candidate = image.get("data-src") or image.get("src")
            if candidate and not candidate.startswith("data:"):
                urls.append(urljoin(source_url, candidate))
        return list(dict.fromkeys(urls))

    def _extract_js_string(self, raw_html: str, variable_name: str) -> str | None:
        pattern = re.compile(
            rf"(?:var\s+)?{re.escape(variable_name)}\s*=\s*(['\"])(.*?)\1(?:\s*\.\w+\([^)]*\))*\s*;?",
            re.DOTALL,
        )
        for text in self._script_texts(raw_html):
            match = pattern.search(text)
            if not match:
                continue
            quote, raw_value = match.groups()
            return self._decode_js_string(raw_value, quote)
        return None

    def _extract_js_number(self, raw_html: str, variable_name: str) -> int | None:
        pattern = re.compile(rf"(?:var\s+)?{re.escape(variable_name)}\s*=\s*['\"]?(\d+)['\"]?\s*;?")
        for text in self._script_texts(raw_html):
            match = pattern.search(text)
            if match:
                return int(match.group(1))
        return None

    def _extract_jsonish_string(self, raw_html: str, key: str) -> str | None:
        pattern = re.compile(rf"['\"]{re.escape(key)}['\"]\s*:\s*(['\"])(.*?)\1", re.DOTALL)
        for text in self._script_texts(raw_html) + [raw_html]:
            match = pattern.search(text)
            if match:
                quote, raw_value = match.groups()
                return self._decode_js_string(raw_value, quote)
        return None

    def _extract_jsonish_number(self, raw_html: str, key: str) -> int | None:
        pattern = re.compile(rf"['\"]{re.escape(key)}['\"]\s*:\s*['\"]?(\d+)['\"]?", re.DOTALL)
        for text in self._script_texts(raw_html) + [raw_html]:
            match = pattern.search(text)
            if match:
                return int(match.group(1))
        return None

    def _script_texts(self, raw_html: str) -> list[str]:
        soup = BeautifulSoup(raw_html, "html.parser")
        texts = [script.string or script.get_text() for script in soup.find_all("script")]
        raw_scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", raw_html, flags=re.DOTALL | re.IGNORECASE)
        texts.extend(raw_scripts)
        return [html_lib.unescape(text) for text in texts if text]

    def _decode_js_string(self, raw_value: str, quote: str) -> str:
        normalized = html_lib.unescape(raw_value).replace("\\/", "/")
        try:
            return str(ast.literal_eval(f"{quote}{normalized}{quote}"))
        except (SyntaxError, ValueError):
            try:
                return json.loads(f"{quote}{normalized}{quote}")
            except json.JSONDecodeError:
                return normalized

    def _clean_title(self, value: str | None) -> str | None:
        if not value:
            return None
        title = re.sub(r"\s+", " ", value).strip()
        if not title or title in {"微信公众平台", "Weixin Official Accounts Platform"}:
            return None
        return title
