from pathlib import Path
from datetime import date

import streamlit as st

from knowledge_compound_os.database import SessionLocal, init_db
from knowledge_compound_os.models import Article, Idea, KnowledgeCard, Product, Topic, WeeklyReview
from knowledge_compound_os.services.article_importer import WeChatVerificationRequiredError
from knowledge_compound_os.services.exporter import MarkdownExporter
from knowledge_compound_os.services.pipeline import KnowledgePipeline
from knowledge_compound_os.services.weekly_review_generator import WeeklyReviewGenerator


st.set_page_config(page_title="Knowledge Compound OS", layout="wide")
init_db()


def main() -> None:
    st.title("Knowledge Compound OS")
    st.caption("Manual knowledge asset system for your own WeChat Official Account articles.")

    db = SessionLocal()
    try:
        render_import(db)
        render_dashboard(db)
    finally:
        db.close()


def render_import(db) -> None:
    with st.sidebar:
        st.header("Import")
        mode = st.radio("Import mode", ["URL", "Manual HTML", "Manual Text"], horizontal=True)
        url = st.text_input("WeChat article URL", placeholder="https://mp.weixin.qq.com/s/...")
        has_permission = st.checkbox(
            "我确认这是我自己的文章，或我已获得导入和分析授权。",
            value=False,
        )
        pasted_html = ""
        manual_title = ""
        manual_author = ""
        manual_publish_date: date | None = None
        manual_body = ""
        if mode == "Manual HTML":
            pasted_html = st.text_area(
                "Article HTML",
                placeholder="在浏览器完成微信验证后，粘贴你自己文章页面的 HTML。",
                height=180,
            )
        elif mode == "Manual Text":
            manual_title = st.text_input("Article title")
            manual_author = st.text_input("Author", value="")
            if st.checkbox("Set publish date", value=False):
                manual_publish_date = st.date_input("Publish date", value=date.today())
            manual_body = st.text_area("Article body text", height=220)
        if st.button("Import and Analyze", type="primary", use_container_width=True):
            if not url.strip():
                st.warning("Paste an article URL first.")
            elif not has_permission:
                st.warning("请先确认文章归属或授权后再导入。")
            elif mode == "Manual HTML" and not pasted_html.strip():
                st.warning("请粘贴文章页面 HTML。")
            elif mode == "Manual Text" and (not manual_title.strip() or not manual_body.strip()):
                st.warning("请填写文章标题和正文。")
            else:
                with st.spinner("Importing and generating knowledge assets..."):
                    try:
                        pipeline = KnowledgePipeline()
                        if mode == "Manual HTML":
                            result = pipeline.import_html_and_enrich(
                                db,
                                source_url=url.strip(),
                                html=pasted_html.strip(),
                            )
                        elif mode == "Manual Text":
                            result = pipeline.import_text_and_enrich(
                                db,
                                source_url=url.strip(),
                                title=manual_title.strip(),
                                body_text=manual_body.strip(),
                                author=manual_author.strip() or None,
                                publish_date=manual_publish_date,
                            )
                        else:
                            result = pipeline.import_and_enrich(db, url.strip())
                        status = "created" if result.created else "updated"
                        st.success(f"Article {status}: {result.article.title}")
                    except WeChatVerificationRequiredError as exc:
                        st.error(str(exc))
                        st.info(
                            "微信没有返回文章正文，而是返回了验证页。请在普通浏览器或微信内完成验证后，"
                            "切换到 Manual HTML，把你自己的文章页面 HTML 粘贴进来导入。"
                        )
                    except Exception as exc:
                        st.error(f"Import failed: {exc}")

        st.divider()
        if st.button("Generate Weekly Review", use_container_width=True):
            try:
                review = WeeklyReviewGenerator().generate(db)
                st.success(f"Weekly review generated: {review.week_start} to {review.week_end}")
            except Exception as exc:
                st.error(f"Review failed: {exc}")


def render_dashboard(db) -> None:
    articles = db.query(Article).order_by(Article.created_at.desc()).all()
    cards = db.query(KnowledgeCard).order_by(KnowledgeCard.created_at.desc()).all()
    ideas = db.query(Idea).order_by(Idea.created_at.desc()).all()
    products = db.query(Product).order_by(Product.created_at.desc()).all()
    topics = db.query(Topic).order_by(Topic.name.asc()).all()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Articles", len(articles))
    col2.metric("Cards", len(cards))
    col3.metric("Ideas", len(ideas))
    col4.metric("Products", len(products))

    tabs = st.tabs(["Articles", "Knowledge Cards", "Ideas", "Products", "Weekly Reviews", "Export"])

    with tabs[0]:
        for article in articles:
            with st.expander(article.title, expanded=False):
                st.write(f"Source: {article.source_url}")
                if article.author:
                    st.write(f"Author: {article.author}")
                if article.publish_date:
                    st.write(f"Published: {article.publish_date}")
                if article.summary:
                    st.subheader("Summary")
                    st.write(article.summary)
                if article.keywords:
                    st.write(f"Keywords: {article.keywords}")
                st.subheader("Markdown")
                st.code(article.markdown[:5000], language="markdown")

    with tabs[1]:
        for card in cards:
            st.subheader(card.title)
            st.write(card.content)
            if card.source_quote:
                st.caption(card.source_quote)
            st.divider()

    with tabs[2]:
        for idea in ideas:
            st.subheader(idea.title)
            st.write(idea.description)
            st.caption(f"Status: {idea.status}")
            st.divider()

    with tabs[3]:
        for product in products:
            st.subheader(product.name)
            st.write(f"Audience: {product.audience}")
            st.write(f"Problem: {product.problem}")
            st.write(f"Format: {product.format}")
            st.write(product.rationale)
            st.divider()

    with tabs[4]:
        reviews = db.query(WeeklyReview).order_by(WeeklyReview.week_start.desc()).all()
        for review in reviews:
            st.subheader(f"{review.week_start} to {review.week_end}")
            st.write(review.summary)
            st.write(review.themes)
            st.write(review.next_actions)
            st.divider()

    with tabs[5]:
        selected_card_ids = st.multiselect("Cards", options=[card.id for card in cards])
        selected_idea_ids = st.multiselect("Ideas", options=[idea.id for idea in ideas])
        selected_cards = [card for card in cards if card.id in selected_card_ids]
        selected_ideas = [idea for idea in ideas if idea.id in selected_idea_ids]
        exported = MarkdownExporter().export_cards_and_ideas(selected_cards, selected_ideas)
        st.download_button(
            "Download Markdown",
            data=exported,
            file_name="knowledge_compound_export.md",
            mime="text/markdown",
        )
        st.code(exported, language="markdown")

    with st.sidebar:
        if topics:
            st.header("Topics")
            st.write(", ".join(topic.name for topic in topics[:30]))
        data_dir = Path("data")
        st.caption(f"Database folder: {data_dir.resolve()}")


if __name__ == "__main__":
    main()
