from knowledge_compound_os.services.article_parser import ArticleParser


def test_parse_wechat_like_article_html() -> None:
    html = """
    <html>
      <head>
        <meta property="og:title" content="Fallback Title" />
        <meta property="article:published_time" content="2025-01-02T10:30:00+08:00" />
      </head>
      <body>
        <h1 id="activity-name"> Knowledge Compound Notes </h1>
        <a id="js_name">My Account</a>
        <div id="js_content">
          <p>第一段内容，关于知识复利和文章资产。</p>
          <p>Second paragraph about reusable cards.</p>
          <img data-src="/image/example.png" />
          <script>window.bad = true;</script>
        </div>
      </body>
    </html>
    """

    parsed = ArticleParser().parse(html, "https://mp.weixin.qq.com/s/example")

    assert parsed.title == "Knowledge Compound Notes"
    assert parsed.author == "My Account"
    assert parsed.publish_date is not None
    assert parsed.publish_date.isoformat() == "2025-01-02"
    assert "第一段内容" in parsed.clean_text
    assert "Second paragraph" in parsed.markdown
    assert "window.bad" not in parsed.clean_text
    assert parsed.image_urls == ["https://mp.weixin.qq.com/image/example.png"]


def test_parse_rejects_empty_html() -> None:
    parser = ArticleParser()

    try:
        parser.parse("", "https://mp.weixin.qq.com/s/example")
    except ValueError as exc:
        assert "empty HTML" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_parse_wechat_script_metadata() -> None:
    html = """
    <html>
      <head>
        <title>微信公众平台</title>
        <script>
          var msg_title = '脚本里的标题'.html(false);
          var nickname = "我的公众号";
          var ct = "1735776000";
        </script>
      </head>
      <body>
        <div id="js_content">
          <p>这是一篇从脚本变量读取元数据的测试文章，正文依然来自 js_content。</p>
        </div>
      </body>
    </html>
    """

    parsed = ArticleParser().parse(html, "https://mp.weixin.qq.com/s/script")

    assert parsed.title == "脚本里的标题"
    assert parsed.author == "我的公众号"
    assert parsed.publish_date is not None
    assert parsed.publish_date.isoformat() == "2025-01-02"
    assert "测试文章" in parsed.clean_text


def test_parse_wechat_jsonish_metadata() -> None:
    html = """
    <html>
      <head>
        <title>微信公众平台</title>
        <script>
          window.cgiData = {
            "ori_title": "对象字段标题",
            "nickname": "对象字段作者",
            "ct": 1735776000
          };
        </script>
      </head>
      <body>
        <div class="rich_media_content">
          <p>这是一篇从对象字段读取元数据的测试文章。</p>
        </div>
      </body>
    </html>
    """

    parsed = ArticleParser().parse(html, "https://mp.weixin.qq.com/s/jsonish")

    assert parsed.title == "对象字段标题"
    assert parsed.author == "对象字段作者"
    assert parsed.publish_date is not None
    assert parsed.publish_date.isoformat() == "2025-01-02"
