"""Source-grounded editing and article structure, independent of model credentials."""
from dataclasses import replace

from src.core.importers.wechat_article import _WechatContentParser
from src.core.services.article_adaptation import adapt_article
from src.core.services.platform_draft import LinkedArticle, export_platform_draft, x_parts


URL = "https://mp.weixin.qq.com/s/test_article"


def test_article_table_and_image_order_survive_export(tmp_path):
    parser = _WechatContentParser()
    parser.feed('<div id="js_content"><h2>结论</h2><p>先说明测试条件。</p>'
                '<table><tr><th><section>型号</section></th><th>值</th></tr>'
                '<tr><td><span>A|B</span></td><td>10</td></tr></table>'
                '<img src="https://example.test/plot"><p>各组耗时对比</p><p>后续记录。</p></div>')
    assert ("row", ("A|B", "10")) in parser.blocks
    blocks = tuple((k, 1 if k=="image" else v) for k, v in parser.blocks)
    image = tmp_path / "plot.png"
    image.write_bytes(b"plot")
    article = LinkedArticle("记录", "原始文字", URL, ("cover.jpg", str(image)), blocks)
    plan = adapt_article(article)
    assert plan.chart == str(image) and plan.figures == ((str(image), "各组耗时对比"),)
    folder = export_platform_draft(tmp_path, "知乎", plan.article_title, plan.article_body,
                                   (str(image),), layout=plan)
    md = (folder/"知乎文章.md").read_text(encoding="utf-8")
    assert "## 结论" in md and "|---|---|" in md and r"A\|B" in md
    assert md.index("配图-01.png") < md.index("各组耗时对比") < md.index("后续记录")
    edited = plan.markdown("已重写全文", (str(image),))
    assert edited.startswith("已重写全文") and "各组耗时" not in edited
    assert "![](" not in plan.markdown(plan.article_body, ())


def test_extract_comparison_without_borrowing_facts():
    source = "我们攒了 500 条工单，做了一次测试。\n\n" + "整理记录。" * 150
    result = "默认设置下，Cat-2 答对 408 条，准确率 81.6%；Dog-3 答对 410 条，准确率 82%。两款模型。"
    article = LinkedArticle("工单怎么选", source+"\n\n"+result, URL)
    plan = adapt_article(article)
    assert plan.comparison and "2条" in plan.short_title and "500条工单" in plan.short_title
    assert "408" in plan.caption and "410" in plan.post and len(x_parts(plan.post)) == 1
    assert "校准" not in plan.caption and "报警" not in plan.caption
    assert plan.post.endswith(URL) and plan.article_body.startswith(result)
    for mismatch in [result.replace("408", "400"), result.replace("默认设置下", "调参后"),
                     result.replace("410", "408"), result.replace("Dog-3", "Cat-2")]:
        assert not adapt_article(replace(article, body=source+"\n\n"+mismatch)).comparison


def test_narrative_article_and_no_media():
    text = "今天去看了家书店。"
    plan = adapt_article(LinkedArticle("旧书", text, URL))
    assert plan.article_body == plan.caption == text
    assert not plan.comparison and not plan.chart and not plan.figures
    assert text in plan.post and plan.post.endswith(URL)
    numbers = "改完索引，查询耗时从 89 毫秒降到 7 毫秒。"
    long = "我们先在本地记录了每次复现的步骤。\n\n"*30 + numbers
    plan = adapt_article(LinkedArticle("记录", long, URL))
    assert plan.caption.startswith(numbers) and plan.post.startswith(numbers)
    assert len(plan.caption) < len(long) and plan.article_body == long


def test_continuous_metric_and_table_comparisons_generalize_across_domains():
    prose_body = (
        "我们先统一了手机亮度与室温。\n\n"
        + "中间记录每一轮测试的操作细节与采样脚本。\n\n" * 18
        + "同一场景下实测，方案A 的平均延迟为 12.5 ms，而方案B 的平均延迟为 28.0 ms。\n\n"
        + "方案A 内存占用仅 310 MB，长时间运行也更稳。\n\n"
        + "如果是端侧部署，我会先选方案A。"
    )
    plan = adapt_article(LinkedArticle("端侧推理对比", prose_body, URL))
    assert plan.comparison is not None
    assert plan.comparison.total == 0
    assert plan.comparison.first == "方案A" and plan.comparison.second == "方案B"
    assert plan.comparison.gap_str == "15.5"
    assert "12.5" in plan.caption and "28" in plan.caption
    assert "310 MB" in plan.caption
    assert "我会先选方案A" in plan.caption
    assert plan.post.endswith(URL) and len(x_parts(plan.post)) == 1

    # Mismatched / tuned conditions must NOT synthesize a baseline comparison
    tuned_body = prose_body.replace("同一场景下实测", "调参后不同测试集下")
    assert adapt_article(LinkedArticle("端侧推理对比", tuned_body, URL)).comparison is None

    # 3-row structured benchmark table comparison
    blocks = (
        ("text", "下面是两款机身在室温 25°C 下的测试汇总。"),
        ("row", ("机型", "续航", "重量")),
        ("row", ("Air-13", "14.5 小时", "1.24 kg")),
        ("row", ("Pro-14", "11.0 小时", "1.55 kg")),
        ("text", "日常出差更推荐 Air-13。"),
    )
    table_article = LinkedArticle("轻薄本续航记录", "原始正文", URL, (), blocks)
    table_plan = adapt_article(table_article)
    assert table_plan.comparison is not None
    assert table_plan.comparison.first == "Air-13" and table_plan.comparison.second == "Pro-14"
    assert table_plan.comparison.subject == "续航" and table_plan.comparison.gap_str == "3.5"
    assert "Air-13" in table_plan.caption and "14.5" in table_plan.caption


def test_supporting_paragraphs_prefer_factual_density_over_boilerplate():
    intro = "今天和大家聊聊我们团队上个月做的一次网关改造背景，当时大家开了三次会讨论排期。"
    filler = "中间我们也考虑过很多取舍，团队同学在白板上画了不少草图，逐步统一了想法。" * 4
    fact_one = "上线后实测接口响应耗时从 240 ms 降到 45 ms，峰值错误率降到 0.02%。"
    fact_two = "实际压测结果显示单机内存占用减少 38%，每月机器成本省了 4200 元。"
    outro = "最后建议先在灰度环境跑满 48 小时再全量切换，避免冷启动抖动。"
    body = "\n\n".join([intro, filler, filler, fact_one, filler, fact_two, outro])
    plan = adapt_article(LinkedArticle("网关改造复盘", body, URL))
    assert fact_one in plan.caption
    assert fact_two in plan.caption
    assert intro not in plan.caption
