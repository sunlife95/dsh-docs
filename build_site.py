"""Build the static site from the two Markdown documents.

Usage:  python build_site.py
Reads:  ../ai-learning-path-agent.md, ../dsh-public-access-plan.md
Writes: docs/*.html  (styles and scripts live in docs/assets and are not touched)
"""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
OUT = ROOT / "docs"

SITE_NAME = "学习与部署"
TODAY = "2026-12-09"

PAGES = [
    {
        "slug": "learning-path",
        "source": WORKSPACE / "ai-learning-path-agent.md",
        "tag": "学习路线",
        "card_title": "从零到能开发自己的 Agent",
        "card_desc": "八个阶段、约 26 小时课程 + 动手，从 AI 心智模型走到毕业项目。基于 Claude Academy 官方课程整理。",
        "card_meta": "8 周 · 5 个阶段 · 含交付物清单",
    },
    {
        "slug": "deployment",
        "source": WORKSPACE / "dsh-public-access-plan.md",
        "tag": "部署方案",
        "card_title": "把 DSH Web GUI 发布到公网",
        "card_desc": "本机、隧道、Codespaces 三种形态的取舍，附带反向代理的硬性要求与安全清单。",
        "card_meta": "3 套方案 · 验收步骤 · 安全边界",
    },
]


# ---------------------------------------------------------------- inline ----

def inline(text: str) -> str:
    """Render inline markdown: code spans, links, bold."""
    codes: list[str] = []

    def stash(m: re.Match[str]) -> str:
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=True)

    def link(m: re.Match[str]) -> str:
        label, href = m.group(1), m.group(2)
        external = re.match(r"^(https?://|#|\.{0,2}/)", href) and "\\" not in href
        if external:
            return f'<a href="{href}">{label}</a>'
        # Windows paths and bare filenames are not reachable from a web page.
        return f"<code>{label}</code>"

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    for idx, code in enumerate(codes):
        text = text.replace(f"\x00{idx}\x00", f"<code>{html.escape(code)}</code>")
    return text


def plain(text: str) -> str:
    """Strip inline markdown for the table of contents."""
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return html.escape(text, quote=False)


# ----------------------------------------------------------------- block ----

def split_row(row: str) -> list[str]:
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    cells, cur, in_code = [], "", False
    for ch in row:
        if ch == "`":
            in_code = not in_code
            cur += ch
        elif ch == "|" and not in_code:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
    cells.append(cur.strip())
    return cells


ITEM_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def render_list(lines: list[str], i: int, n: int) -> tuple[str, int]:
    items: list[tuple[int, bool, str, bool | None]] = []
    while i < n:
        m = ITEM_RE.match(lines[i])
        if not m:
            break
        indent = len(m.group(1))
        ordered = m.group(2)[0].isdigit()
        text = m.group(3)
        checked = None
        tm = re.match(r"^\[([ xX])\]\s+(.*)$", text)
        if tm:
            checked = tm.group(1).lower() == "x"
            text = tm.group(2)
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not ITEM_RE.match(lines[i])
            and lines[i].startswith("  ")
            and not lines[i].strip().startswith("```")
        ):
            text += " " + lines[i].strip()
            i += 1
        items.append((indent, ordered, text, checked))

    out: list[str] = []
    stack: list[tuple[int, str]] = []

    def close_last() -> None:
        out.append("</li>")

    def open_tag(tag: str, checked: bool | None) -> str:
        klass = ' class="task-list"' if checked is not None else ""
        return f"<{tag}{klass}>"

    for indent, ordered, text, checked in items:
        tag = "ol" if ordered else "ul"
        if not stack:
            stack.append((indent, tag))
            out.append(open_tag(tag, checked))
        else:
            while stack and indent < stack[-1][0]:
                close_last()
                out.append(f"</{stack[-1][1]}>")
                stack.pop()
            if not stack:
                stack.append((indent, tag))
                out.append(f"<{tag}>")
            elif indent > stack[-1][0]:
                stack.append((indent, tag))
                out.append(open_tag(tag, checked))
            elif tag != stack[-1][1]:
                close_last()
                out.append(f"</{stack[-1][1]}>")
                stack.pop()
                stack.append((indent, tag))
                out.append(f"<{tag}>")
            else:
                close_last()
        out.append(f"<li>{inline(text)}")

    while stack:
        close_last()
        out.append(f"</{stack[-1][1]}>")
        stack.pop()

    return "".join(out), i


def convert(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md.splitlines()
    n = len(lines)
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    i = 0

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        fence = re.match(r"^```(\S*)", line)
        if fence:
            lang = fence.group(1)
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{lang}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(buf))}</code></pre>")
            continue

        if re.match(r"^\s*---\s*$", line):
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and lines[j].startswith("#"):
                i += 1  # the heading's own rule replaces it
                continue
            out.append("<hr>")
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            text = heading.group(2).strip()
            i += 1
            hid = f"s{len(toc) + 1}"
            if level > 1:
                toc.append((level, hid, plain(text)))
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>')
            continue

        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            parts = [p.strip() for p in buf if p.strip()]
            body = ""
            for part in parts:
                if body and not re.search(r"[。！？；：、，」）]$", body):
                    body += " "
                body += part
            out.append(f"<blockquote><p>{inline(body)}</p></blockquote>")
            continue

        if line.lstrip().startswith("|"):
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                rows.append(lines[i])
                i += 1
            if rows:
                head = split_row(rows[0])
                body = [split_row(r) for r in rows[2:]] if len(rows) > 2 else []
                cells = "".join(f"<th>{inline(c)}</th>" for c in head)
                trs = []
                for row in body:
                    tds = "".join(f"<td>{inline(c)}</td>" for c in row)
                    trs.append(f"<tr>{tds}</tr>")
                out.append(
                    '<div class="table-scroll"><table><thead><tr>'
                    + cells
                    + "</tr></thead><tbody>"
                    + "".join(trs)
                    + "</tbody></table></div>"
                )
            continue

        if ITEM_RE.match(line):
            block, i = render_list(lines, i, n)
            out.append(block)
            continue

        para = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not (
            lines[i].startswith(("#", "```", ">", "|"))
            or RE_HR.match(lines[i])
            or ITEM_RE.match(lines[i])
        ):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")

    return "\n".join(out), toc


RE_HR = re.compile(r"^\s*---\s*$")


def render_toc(toc: list[tuple[int, str, str]]) -> str:
    items: list[str] = []
    open_sub = False
    for level, hid, text in toc:
        if level == 2:
            if open_sub:
                items.append("</ul></li>")
                open_sub = False
            elif items:
                items.append("</li>")
            items.append(f'<li><a href="#{hid}">{text}</a>')
        elif level == 3:
            if not open_sub:
                items.append("<ul>")
                open_sub = True
            items.append(f'<li><a href="#{hid}">{text}</a></li>')
    if open_sub:
        items.append("</ul></li>")
    elif items:
        items.append("</li>")
    return "<ul>" + "".join(items) + "</ul>"


# ------------------------------------------------------------------ pages ----

PAGE_TMPL = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {site}</title>
<meta name="description" content="{desc}">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="topbar">
  <a class="brand" href="index.html"><span class="dot"></span><span class="name">{site}</span></a>
  <nav class="topnav">
    <a href="index.html"{home_cur}>首页</a>
    <a href="learning-path.html"{learn_cur}>学习路线</a>
    <a href="deployment.html"{deploy_cur}>部署方案</a>
  </nav>
</header>
<div class="shell">
  <aside class="toc">
    <p class="toc-title">本页目录</p>
    {toc}
  </aside>
  <main>
    <article>
      {body}
      <footer class="pagefoot">
        <span>生成于 {today}</span>
        <span>纯静态站点 · 无后端 · 无追踪</span>
        <a href="index.html">← 回到首页</a>
      </footer>
    </article>
  </main>
</div>
<script src="assets/app.js"></script>
</body>
</html>
"""

INDEX_TMPL = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{site}</title>
<meta name="description" content="AI 学习路线与 DSH 部署方案，两份可以随时查阅的静态文档。">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="topbar">
  <a class="brand" href="index.html"><span class="dot"></span><span class="name">{site}</span></a>
  <nav class="topnav">
    <a href="index.html" aria-current="page">首页</a>
    <a href="learning-path.html">学习路线</a>
    <a href="deployment.html">部署方案</a>
  </nav>
</header>
<section class="hero">
  <span class="kicker">Static docs</span>
  <h1>从学 AI 到把 AI 跑起来</h1>
  <p class="lede">两件事：一条从零走到能开发 agent 的学习路径，一套把本地 GUI 安全发布出去的可选方案。都是静态页面，手机、平板、别人的电脑，打开链接就能看。</p>
</section>
<div class="cards">
{cards}
</div>
<div class="homenote">
  <h2>关于这个站点</h2>
  <p>内容由文档生成，样式只有一个 CSS 文件，没有任何外部依赖与追踪脚本，可以直接离线打开。要更新内容，改 Markdown 后重新生成即可。</p>
</div>
</body>
</html>
"""


def card(page: dict) -> str:
    return f"""  <a class="card" href="{page['slug']}.html">
    <span class="tag">{page['tag']}</span>
    <h2>{page['card_title']}</h2>
    <p>{page['card_desc']}</p>
    <span class="meta">{page['card_meta']} →</span>
  </a>"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    for page in PAGES:
        md = page["source"].read_text(encoding="utf-8")
        body, toc = convert(md)
        title_match = re.search(r"^#\s+(.*)$", md, re.MULTILINE)
        title = page["card_title"]
        if title_match:
            title = re.sub(r"[*`]", "", title_match.group(1)).strip()
            body = re.sub(r"<h1 id=\"s\d+\">.*?</h1>\s*", "", body, count=1, flags=re.S)

        doc = PAGE_TMPL.format(
            title=html.escape(title, quote=False),
            site=SITE_NAME,
            desc=html.escape(page["card_desc"], quote=True),
            toc=render_toc(toc),
            body=body,
            today=TODAY,
            home_cur="",
            learn_cur=' aria-current="page"' if page["slug"] == "learning-path" else "",
            deploy_cur=' aria-current="page"' if page["slug"] == "deployment" else "",
        )
        (OUT / f"{page['slug']}.html").write_text(doc, encoding="utf-8")
        print(f"wrote {page['slug']}.html  ({len(doc) // 1024} KB, {len(toc)} toc entries)")

    index = INDEX_TMPL.format(
        site=SITE_NAME,
        cards="\n".join(card(p) for p in PAGES),
    )
    (OUT / "index.html").write_text(index, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print("wrote index.html, .nojekyll")


if __name__ == "__main__":
    main()

