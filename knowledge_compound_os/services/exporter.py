from knowledge_compound_os.models import Idea, KnowledgeCard


class MarkdownExporter:
    def export_cards_and_ideas(self, cards: list[KnowledgeCard], ideas: list[Idea]) -> str:
        chunks = ["# Knowledge Compound Export"]
        if cards:
            chunks.append("\n## Knowledge Cards")
            for card in cards:
                chunks.append(f"\n### {card.title}\n\n{card.content}")
                if card.source_quote:
                    chunks.append(f"\n> {card.source_quote}")
        if ideas:
            chunks.append("\n## Article Ideas")
            for idea in ideas:
                chunks.append(f"\n### {idea.title}\n\n{idea.description}")
        return "\n".join(chunks).strip() + "\n"

