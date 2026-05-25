import json
import re
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from knowledge_compound_os.config import Settings, get_settings
from knowledge_compound_os.schemas import GeneratedKnowledge


class AIExtractionService:
    """Generate structured knowledge assets from an article."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = OpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    def extract(self, title: str, clean_text: str) -> GeneratedKnowledge:
        if not clean_text.strip():
            raise ValueError("Cannot generate knowledge assets from empty article text.")
        if self.client:
            try:
                return self._extract_with_openai(title, clean_text)
            except Exception:
                return self._fallback_extract(title, clean_text)
        return self._fallback_extract(title, clean_text)

    def _extract_with_openai(self, title: str, clean_text: str) -> GeneratedKnowledge:
        prompt = self._build_prompt(title, clean_text[:12000])
        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You transform the user's own article into structured personal knowledge "
                        "assets. Return only valid JSON."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        try:
            payload: dict[str, Any] = json.loads(content)
            return GeneratedKnowledge.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise RuntimeError("LLM returned invalid structured output.") from exc

    def _build_prompt(self, title: str, clean_text: str) -> str:
        return f"""
Article title: {title}

Article text:
{clean_text}

Create JSON with this exact shape:
{{
  "summary": "one concise paragraph",
  "keywords": ["keyword"],
  "topic_tags": ["topic"],
  "knowledge_cards": [
    {{"title": "card title", "content": "reusable insight", "card_type": "insight", "source_quote": "short quote or empty"}}
  ],
  "article_ideas": [
    {{"title": "future article title", "description": "angle and promise"}}
  ],
  "product_ideas": [
    {{"name": "product name", "audience": "target audience", "problem": "problem solved", "format": "course/tool/template/community", "rationale": "why it fits"}}
  ]
}}
""".strip()

    def _fallback_extract(self, title: str, clean_text: str) -> GeneratedKnowledge:
        sentences = self._sentences(clean_text)
        summary = " ".join(sentences[:3])[:1000] or title
        keywords = self._keywords(clean_text)
        topics = keywords[:5] or [title[:40]]
        cards = []
        for idx, sentence in enumerate(sentences[:5], start=1):
            cards.append(
                {
                    "title": f"{title} - Card {idx}",
                    "content": sentence,
                    "card_type": "insight",
                    "source_quote": sentence[:240],
                }
            )

        article_ideas = [
            {
                "title": f"Deep dive: {topic}",
                "description": f"Expand the article's discussion of {topic} into a practical essay.",
            }
            for topic in topics[:3]
        ]
        product_ideas = [
            {
                "name": f"{topics[0]} Playbook" if topics else f"{title} Playbook",
                "audience": "Readers of the account",
                "problem": "Turn scattered insight into a repeatable personal knowledge workflow.",
                "format": "template",
                "rationale": "The article contains reusable patterns that can become a compact product.",
            }
        ]

        return GeneratedKnowledge(
            summary=summary,
            keywords=keywords[:10],
            topic_tags=topics[:6],
            knowledge_cards=cards,
            article_ideas=article_ideas,
            product_ideas=product_ideas,
        )

    def _sentences(self, text: str) -> list[str]:
        parts = re.split(r"(?<=[。！？.!?])\s+|\n+", text)
        return [part.strip() for part in parts if len(part.strip()) > 20]

    def _keywords(self, text: str) -> list[str]:
        tokens = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_-]{2,}", text.lower())
        stopwords = {
            "the",
            "and",
            "for",
            "with",
            "this",
            "that",
            "from",
            "your",
            "文章",
            "一个",
            "我们",
            "自己",
            "可以",
        }
        counts: dict[str, int] = {}
        for token in tokens:
            if token in stopwords:
                continue
            counts[token] = counts.get(token, 0) + 1
        return [word for word, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)]

