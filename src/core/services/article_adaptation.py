"""Source-based editing for cross-posts. Never send articles to a model."""
from dataclasses import dataclass
from pathlib import Path
import re

from src.core.services.platform_draft import public_article_url, x_parts, x_share_text, xhs_draft


_MISMATCH_RE = re.compile(r"调参后|调整后|交叉验证|调过|调完|不同测试集|不同条件|并非|不是默认|未按默认")
_BASELINE_RE = re.compile(
    r"(默认设置|不调参数|同(?:一批|一场景|场景|条件|环境|画质|配置|负载)|标准设置|统一测试)"
)
_METRIC_NOUNS = (
    "平均耗时|中位延迟|平均延迟|响应耗时|启动耗时|推理耗时|构建耗时|查询耗时|耗时|延迟|"
    "平均帧率|帧率|续航|功耗|内存占用|显存占用|包体积|体积|吞吐量|吞吐|速度|得分|跑分"
)
_METRIC_UNITS = r"毫秒|ms|秒|分钟|小时|fps|FPS|帧|W|瓦|MB|GB|KB|QPS|分"


def _fmt_num(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    if float(value).is_integer():
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


@dataclass(frozen=True)
class Comparison:
    total: int
    unit: str
    subject: str
    first: str
    second: str
    a: int | float
    b: int | float
    paragraph: str
    verb: str = "答对"
    condition: str = "默认设置"
    metric_label: str = "答对数量"

    @property
    def gap_str(self) -> str:
        return _fmt_num(round(abs(self.a - self.b), 4))

    @property
    def headline(self) -> str:
        if self.total > 0:
            actor = "两款模型" if "模型" in self.paragraph else f"{self.first}与{self.second}"
            return f"{self.total}{self.unit}{self.subject}，{actor}只差{self.gap_str}{self.unit}"
        return f"{self.subject}实测：{self.first} {_fmt_num(self.a)}{self.unit} vs {self.second} {_fmt_num(self.b)}{self.unit}"

    @property
    def article_headline(self) -> str:
        if self.total > 0:
            return (
                f"{self.total} {self.unit}{self.subject}只差 {self.gap_str} {self.unit}，"
                f"{self.first} 和 {self.second} 怎么选？"
            )
        return (
            f"{self.subject}相差 {self.gap_str} {self.unit}，"
            f"{self.first} 和 {self.second} 实测怎么选？"
        )

    @property
    def sentence(self) -> str:
        prefix = self.condition if self.condition.endswith("下") else f"{self.condition}下"
        return (
            f"{prefix}，{self.first} {self.verb} {_fmt_num(self.a)} {self.unit}，"
            f"{self.second} {self.verb} {_fmt_num(self.b)} {self.unit}。"
        )


@dataclass(frozen=True)
class Adaptation:
    short_title: str
    caption: str
    article_title: str
    article_body: str
    post: str
    figures: tuple  # (local path, caption or next paragraph)
    headings: tuple
    tables: tuple
    chart: str
    comparison: Comparison | None
    calibration: tuple[str, str] | None

    def markdown(self, body, images):
        """Insert links only at unambiguous, still-present paragraph boundaries."""
        parts = body.split("\n\n")
        for heading in self.headings:
            if parts.count(heading) == 1:
                parts[parts.index(heading)] = "## " + heading
        for table in self.tables:
            plain = _plain_table(table)
            if parts.count(plain) == 1:
                parts[parts.index(plain)] = _markdown_table(table)
        names = {p: f"配图-{i:02d}{Path(p).suffix.lower()}" for i, p in enumerate(images, 1)}
        placed = set()
        for path, anchor in self.figures:
            if path in names and anchor and parts.count(anchor) == 1:
                parts.insert(parts.index(anchor), f"![]({names[path]})")
                placed.add(path)
        parts.extend(f"![]({name})" for path, name in names.items() if path not in placed)
        return "\n\n".join(parts)


def _plain_table(rows):
    return "\n".join(" ｜ ".join(row) for row in rows)


def _markdown_table(rows):
    if any(len(r) != len(rows[0]) for r in rows):
        return _plain_table(rows)
    lines = ["| " + " | ".join(cell.replace("|", r"\|") for cell in row) + " |" for row in rows]
    lines.insert(1, "|" + "---|" * len(rows[0]))
    return "\n".join(lines)


def _count_comparison(paragraphs):
    """Compare verified counts on a shared denominator under identical baseline settings."""
    sample = re.compile(r"(?<![\d.])([1-9]\d*)\s*([条张道个次例题项篇])\s*([\u4e00-\u9fff]{1,8})(?=[，。、「」\s])")
    sizes = [m.groups() for p in paragraphs for m in sample.finditer(p)]
    result = re.compile(
        r"([A-Za-z\u4e00-\u9fff][\w.+/-]{0,24}?)\s*(?:按默认\s*[\d.]*\s*(?:门槛|阈值)?)?\s*"
        r"(答对|命中|通过|识别出|检出|完成)\s*(\d+)\s*([条张道个次例题项篇])，(?:准确率|通过率|命中率|检出率|成功率)\s*(\d+(?:\.\d+)?)%"
    )
    for p in paragraphs:
        base_match = _BASELINE_RE.search(p)
        if not base_match or _MISMATCH_RE.search(p):
            continue
        pair = result.findall(p)
        if (
            len(pair) != 2
            or pair[0][0] == pair[1][0]
            or pair[0][1] != pair[1][1]
            or pair[0][3] != pair[1][3]
            or any(len(row[2]) > 9 or len(row[4]) > 15 for row in pair)
        ):
            continue
        verb = pair[0][1]
        unit = pair[0][3]
        for size, s_unit, subject in sizes:
            if s_unit != unit or subject.startswith(("样本", "测试集")) or len(size) > 9:
                continue
            n = int(size)
            a, b = int(pair[0][2]), int(pair[1][2])
            if not (0 < abs(a - b) <= max(1, n // 5) and max(a, b) <= n):
                continue
            if "模型" in p and abs(a - b) > n / 20:
                continue
            if all(0 <= float(r[4]) <= 100 and abs(100 * int(r[2]) / n - float(r[4])) <= 0.051 for r in pair):
                cond = "默认设置" if "默认" in base_match.group(1) or "不调参数" in base_match.group(1) else base_match.group(1)
                return Comparison(
                    n,
                    unit,
                    subject,
                    pair[0][0],
                    pair[1][0],
                    a,
                    b,
                    p,
                    verb=verb,
                    condition=cond,
                    metric_label=f"{verb}数量",
                )
    return None


def _metric_comparison(paragraphs):
    """Compare two contenders measured on the same continuous metric and unit in one paragraph."""
    item_re = re.compile(
        rf"([A-Za-z\u4e00-\u9fff][\w.+/-]{{0,22}}?)\s*(?:的)?({_METRIC_NOUNS})\s*(?:为|是|仅|约|达到)?\s*"
        rf"(\d+(?:\.\d+)?)\s*({_METRIC_UNITS})(?![A-Za-z])"
    )
    prefix_re = re.compile(r"^(?:其中|而|但|不过|相比之下|实测显示|结果显示|测试发现)")
    stopwords = {"同场景", "同一场景", "同一批", "默认设置", "不调参数", "统一测试", "标准设置", "实测"}
    for p in paragraphs:
        base_match = _BASELINE_RE.search(p)
        if not base_match or _MISMATCH_RE.search(p):
            continue
        matches = item_re.findall(p)
        if len(matches) != 2:
            continue
        (name_a, metric_a, val_a, unit_a), (name_b, metric_b, val_b, unit_b) = matches
        name_a = prefix_re.sub("", name_a.strip("，、；： ")).strip()
        name_b = prefix_re.sub("", name_b.strip("，、；： ")).strip()
        if (
            not name_a
            or not name_b
            or name_a == name_b
            or metric_a != metric_b
            or unit_a != unit_b
            or name_a in stopwords
            or name_b in stopwords
        ):
            continue
        fa = int(val_a) if val_a.isdigit() else float(val_a)
        fb = int(val_b) if val_b.isdigit() else float(val_b)
        if fa == fb or min(fa, fb) <= 0:
            continue
        cond = base_match.group(1) + ("实测" if "实测" in p and "实测" not in base_match.group(1) else "")
        return Comparison(
            0,
            unit_a,
            metric_a,
            name_a,
            name_b,
            fa,
            fb,
            p,
            verb=metric_a,
            condition=cond,
            metric_label=f"{metric_a}（{unit_a}）",
        )
    return None


def _table_comparison(tables):
    """Extract a clean 2-contender comparison from a 3-row structured benchmark table."""
    cell_num_re = re.compile(rf"^\s*(\d+(?:\.\d+)?)\s*({_METRIC_UNITS})\s*$")
    for table in tables:
        if len(table) != 3 or len(table[0]) < 2:
            continue
        header, row_a, row_b = table
        if len(row_a) != len(header) or len(row_b) != len(header):
            continue
        name_a, name_b = row_a[0].strip(), row_b[0].strip()
        if not name_a or not name_b or name_a == name_b:
            continue
        for col_idx in range(1, len(header)):
            metric_col = header[col_idx].strip()
            ma = cell_num_re.match(row_a[col_idx])
            mb = cell_num_re.match(row_b[col_idx])
            if not metric_col or not ma or not mb or ma.group(2) != mb.group(2):
                continue
            unit = ma.group(2)
            fa = int(ma.group(1)) if ma.group(1).isdigit() else float(ma.group(1))
            fb = int(mb.group(1)) if mb.group(1).isdigit() else float(mb.group(1))
            if fa == fb:
                continue
            return Comparison(
                0,
                unit,
                metric_col,
                name_a,
                name_b,
                fa,
                fb,
                _plain_table(table),
                verb=metric_col,
                condition="表格实测",
                metric_label=f"{metric_col}（{unit}）",
            )
    return None


def _comparison(paragraphs, tables=()):
    return _count_comparison(paragraphs) or _metric_comparison(paragraphs) or _table_comparison(tables)


def _clean(text):
    text = re.sub(r"^(?:最后说下结论|最后简单总结一下|总的来说|综上所述)[，、：]?", "", text)
    text = re.sub(r"^(?:如果要是|如果说要)", "如果", text)
    text = re.sub(r"^(?:到底差多少|结果如何)[，？](?=我们)", "", text)
    text = re.sub(r"([A-Za-z0-9])则值得", r"\1 则值得", text)
    return text.strip()


def _score(text):
    if len(text) < 12 or len(text) > 260 or re.search(r"扫码|关注我们|公众号后台|https?://", text):
        return 0
    score = (
        2
        if re.search(
            r"\d+(?:\.\d+)?\s*(?:%|毫秒|ms|秒|分钟|小时|元|万|倍|帧|fps|FPS|Hz|W|瓦|GB|MB|KB|mAh|kg|g|°C|分贝|dB)",
            text,
        )
        else 0
    )
    score += 3 if re.search(r"准确率|命中率|通过率|降到|降至|缩短|提升|减少|从.+到|省了|多花|少花|耗时|延迟|续航|功耗", text) else 0
    score += 2 if re.search(r"实测|结果|对比|发现|结论|建议|总结|避坑|最后|实际|用了", text) else 0
    return score


def _sections(article):
    paragraphs, headings, tables, figures = [], [], [], []
    blocks = article.blocks or tuple(("text", p) for p in article.body.split("\n\n"))
    pending = []
    used = set()
    rows = []
    credit = ""
    for kind, value in (*blocks, ("end", "")):
        if kind == "row":
            rows.append(value)
            continue
        if rows:
            tables.append(tuple(rows))
            paragraphs.append(_plain_table(rows))
            rows = []
        if kind == "image":
            if 0 <= value < len(article.images) and value not in used:
                pending.append(article.images[value])
                used.add(value)
            continue
        if kind == "end":
            break
        text = _clean(value)
        if kind == "heading":
            headings.append(text)
        if re.search(r"由.{1,40}(?:完成并整理|撰写|整理发布)", text):
            credit = re.split(r"[。，]", text, 1)[0].rstrip("。") + "。"
        if re.search(r"欢迎.{0,10}公众号后台|扫码关注|点击阅读原文", text):
            text = "。".join(
                s for s in text.split("。") if not re.search(r"公众号后台|扫码关注|点击阅读原文|欢迎关注", s)
            ).strip()
            if not text:
                continue
        if text:
            figures.extend((path, text) for path in pending)
            pending.clear()
            paragraphs.append(text)
    figures.extend((p, "") for p in pending)
    return paragraphs, headings, tables, figures, credit


def _chart_score(caption):
    if len(caption) > 100:
        return 0
    score = 4 if re.search(r"对比|准确率|耗时|延迟|续航|功耗|帧率|变化趋势|测试结果|实测|排名", caption) else 0
    return score + int(bool(re.search(r"统计|分布|曲线|柱状|折线|图表", caption)))


def _secondary_tradeoff(candidates, pair: Comparison) -> tuple[str, str]:
    """Find a secondary measured trade-off paragraph mentioning either contender without fabricating domain words."""
    tradeoff_re = re.compile(r"延迟|耗时|吞吐|QPS|显存|内存|功耗|续航|成本|价格|体积|包体积|帧率")
    for p in candidates:
        if p == pair.paragraph or len(p) > 220:
            continue
        if (pair.first in p or pair.second in p) and tradeoff_re.search(p) and re.search(r"\d", p):
            clean_p = p if p.endswith(("。", "！", "？")) else p + "。"
            first_sentence = re.split(r"(?<=[。！？])", clean_p)[0]
            return clean_p, first_sentence
    return "", ""


def _methodology_caveat(candidates) -> tuple[list[str], tuple[str, str] | None]:
    """Preserve author warnings when a tuned or cross-validated figure is not comparable to baseline results."""
    validation = next((p for p in candidates if re.search(r"交叉验证|调参|调过阈值", p) and "%" in p), "")
    caution = next((p for p in candidates if re.search(r"不能拿|不能直接|不宜直接|口径不同", p)), "")
    if validation and caution:
        other = re.search(r"[A-Za-z][A-Za-z0-9.]*-[A-Za-z0-9.-]+", validation)
        score = re.search(r"(?:平均|均值|达到)[^。%\d]*(\d+(?:\.\d+)?%)", validation) or re.search(
            r"(\d+(?:\.\d+)?%)", validation
        )
        folds = re.search(r"([一二三四五六七八九十\d]+)(?:份|折)做?交叉验证", validation)
        calibration = None
        if other and score and other.group(0) in caution and score.group(1) in caution:
            note = f"调过参数，取{folds.group(1)}折交叉验证均值" if folds else "测试条件经过调参，口径不同"
            calibration = (f"{other.group(0)} 的 {score.group(1)} 怎么算的？", note)
        return ([validation] if validation == caution else [validation, caution]), calibration
    if caution and len(caution) <= 160:
        return [caution], None
    return [], None


def adapt_article(article):
    """Keep the full article. Short formats select evidence, not the first N characters."""
    paragraphs, headings, tables, figures, credit = _sections(article)
    captions = {caption for _, caption in figures if len(caption) < 100}
    candidates = [p for p in paragraphs if p not in captions and p not in headings and " ｜ " not in p]
    pair = _comparison(candidates, tables)
    chart = max(figures, key=lambda f: _chart_score(f[1]), default=("", ""))
    chart = chart[0] if _chart_score(chart[1]) else ""
    title = article.title
    short_title = title
    pieces = []
    calibration = None
    post_lines = []
    if pair:
        short_title = pair.headline
        title = pair.article_headline
        result = pair.sentence
        if pair.total > 0:
            sample = next(
                (
                    s
                    for s in candidates
                    if f"{pair.total}" in s and pair.subject in s and len(s) < 85 and s.endswith("。")
                ),
                "",
            )
            pieces = [sample, result]
            post_lines = [
                f"同一批 {pair.total} {pair.unit}{pair.subject}，按{pair.condition}跑，"
                + result.split("，", 1)[1]
            ]
        else:
            pieces = [result]
            post_lines = [result]
        if pair.paragraph in paragraphs:
            paragraphs.remove(pair.paragraph)
            paragraphs.insert(0, pair.paragraph)
        extra_body, extra_post = _secondary_tradeoff(candidates, pair)
        if extra_body:
            pieces.append(extra_body)
            if extra_post:
                post_lines.append(extra_post)
        caveat_lines, calibration = _methodology_caveat(candidates)
        pieces.extend(caveat_lines)
        for p in candidates:
            if p not in pieces and re.search(r"我会先|建议先|我更愿意|我会选|更推荐|适合选", p):
                pieces.append(p)
                break
        if credit:
            pieces.append(credit)
    else:
        lead = max(candidates, key=_score, default="")
        if len(article.body) > 350 and _score(lead) >= 4:
            pieces = [lead]
            post_lines = [lead]
            eligible = [
                (idx, p)
                for idx, p in enumerate(candidates)
                if p != lead and 20 < len(p) <= 190 and not p.startswith(("关于我们", "欢迎"))
            ]
            # Rank supporting paragraphs by factual density first, then restore original reading order.
            top_supporting = sorted(eligible, key=lambda item: (-_score(item[1]), item[0]))[:2]
            for _, p in sorted(top_supporting, key=lambda item: item[0]):
                pieces.append(p)
    if pieces:
        body = "\n\n".join(dict.fromkeys(s for s in pieces if s))
    else:
        body = "\n\n".join(candidates) or article.body
    short_title, caption = xhs_draft(short_title, body)
    post = x_share_text(article.title, article.body, article.url)
    url = public_article_url(article.url)
    if post_lines and url:
        for count in range(len(post_lines), 0, -1):
            candidate = "\n\n".join(post_lines[:count] + [url])
            if len(x_parts(candidate)) == 1:
                post = candidate
                break
        else:
            sentences = re.split(r"(?<=[。！？])", post_lines[0])
            first = sentences[0]
            if first.endswith(("。", "？", "！")) and len(x_parts(first + "\n\n" + url)) == 1:
                post = first + "\n\n" + url
    return Adaptation(
        short_title,
        caption,
        title,
        "\n\n".join(paragraphs),
        post,
        tuple(figures),
        tuple(headings),
        tuple(tables),
        chart,
        pair,
        calibration,
    )
