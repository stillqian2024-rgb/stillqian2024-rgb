import re

from bs4 import BeautifulSoup
from markdownify import markdownify as html_to_markdown


class MarkdownCleaner:
    """Convert article HTML into stable Markdown and plain text."""

    def html_to_clean_text(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        for node in soup(["script", "style", "noscript", "iframe"]):
            node.decompose()
        text = soup.get_text("\n")
        return self._normalize_text(text)

    def html_to_markdown(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")
        for node in soup(["script", "style", "noscript", "iframe"]):
            node.decompose()
        markdown = html_to_markdown(str(soup), heading_style="ATX", bullets="-")
        markdown = re.sub(r"\n{3,}", "\n\n", markdown)
        markdown = re.sub(r"[ \t]+\n", "\n", markdown)
        return markdown.strip()

    def _normalize_text(self, text: str) -> str:
        lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
        meaningful = [line for line in lines if line]
        return "\n".join(meaningful)

