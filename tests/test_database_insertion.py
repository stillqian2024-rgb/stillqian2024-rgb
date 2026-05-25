from datetime import date

from knowledge_compound_os.models import Article
from knowledge_compound_os.services.article_importer import ArticleImporter, WeChatVerificationRequiredError
from knowledge_compound_os.services.article_parser import ParsedArticle


def make_parsed(title: str = "Original Title") -> ParsedArticle:
    return ParsedArticle(
        source_url="https://mp.weixin.qq.com/s/owned",
        title=title,
        author="Me",
        publish_date=date(2025, 1, 2),
        raw_html="<html></html>",
        clean_text="Clean article text",
        markdown="# Clean article text",
        image_urls=[],
    )


def test_save_parsed_article_inserts_record(db_session) -> None:
    importer = ArticleImporter()

    result = importer.save_parsed(db_session, make_parsed())

    assert result.created is True
    assert result.article.id is not None
    saved = db_session.query(Article).one()
    assert saved.title == "Original Title"
    assert saved.markdown == "# Clean article text"


def test_save_parsed_article_updates_existing_record(db_session) -> None:
    importer = ArticleImporter()
    importer.save_parsed(db_session, make_parsed())

    result = importer.save_parsed(db_session, make_parsed(title="Updated Title"))

    assert result.created is False
    assert db_session.query(Article).count() == 1
    assert db_session.query(Article).one().title == "Updated Title"


def test_import_html_rejects_wechat_verification_page(db_session) -> None:
    importer = ArticleImporter()
    html = """
    <html>
      <body>
        <h2 class="weui-msg__title">环境异常</h2>
        <p>当前环境异常，完成验证后即可继续访问。</p>
        <a id="js_verify">去验证</a>
        <script src="https://captcha.gtimg.com/TCaptcha.js"></script>
      </body>
    </html>
    """

    try:
        importer.import_html(db_session, "https://mp.weixin.qq.com/s/example", html)
    except WeChatVerificationRequiredError as exc:
        assert "verification page" in str(exc)
    else:
        raise AssertionError("Expected WeChatVerificationRequiredError")


def test_import_text_inserts_record(db_session) -> None:
    importer = ArticleImporter()

    result = importer.import_text(
        db_session,
        source_url="https://mp.weixin.qq.com/s/manual",
        title="手动导入文章",
        author="Me",
        body_text="第一段正文。\n第二段正文，关于知识卡片。",
    )

    assert result.created is True
    saved = db_session.query(Article).one()
    assert saved.title == "手动导入文章"
    assert saved.author == "Me"
    assert "知识卡片" in saved.clean_text
    assert saved.markdown.startswith("# 手动导入文章")
