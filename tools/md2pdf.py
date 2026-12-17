#!/usr/bin/env python3
"""간단한 Markdown → HTML → PDF (Playwright 인쇄). 한글 폰트는 시스템 기본 사용.

사용: python3 tools/md2pdf.py <입력.md> [출력.pdf]
지원: 제목, 문단, 표, 목록, 인용, 구분선, 코드블록, 굵게, 인라인코드, 링크
"""
import html
import os
import re
import sys

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")


def inline(t):
    t = html.escape(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def convert(md):
    lines = md.split("\n")
    out, i = [], 0
    in_code = False
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("```"):
            if not in_code:
                out.append("<pre>")
                in_code = True
            else:
                out.append("</pre>")
                in_code = False
            i += 1
            continue
        if in_code:
            out.append(html.escape(ln))
            i += 1
            continue
        if re.match(r"^\s*$", ln):
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,})\s*$", ln):
            out.append("<hr>")
            i += 1
            continue
        if ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in header) + "</tr></thead><tbody>")
            for r in rows:
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append("</tbody></table>")
            continue
        if re.match(r"^\s*([-*+]|\d+\.)\s+", ln):
            ordered = bool(re.match(r"^\s*\d+\.", ln))
            tag = "ol" if ordered else "ul"
            items = []
            while i < len(lines) and re.match(r"^\s*([-*+]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*+]|\d+\.)\s+", "", lines[i]))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if ln.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").rstrip())
                i += 1
            out.append("<blockquote>" + inline(" ".join(buf)) + "</blockquote>")
            continue
        buf = [ln]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,6}\s|\s*\||\s*([-*+]|\d+\.)\s|>|```)", lines[i]):
            buf.append(lines[i])
            i += 1
        out.append("<p>" + inline(" ".join(x.strip() for x in buf)) + "</p>")
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Noto Sans KR','Malgun Gothic','Apple SD Gothic Neo',sans-serif; font-size: 10.5pt; line-height: 1.62; color:#1b1b1b; }
h1 { font-size: 19pt; border-bottom: 2px solid #b3894a; padding-bottom: 6px; }
h2 { font-size: 14pt; margin-top: 20px; border-bottom: 1px solid #ddd; padding-bottom: 3px; }
h3 { font-size: 11.8pt; margin-top: 14px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.2pt; }
th, td { border: 1px solid #cfcfcf; padding: 4px 6px; vertical-align: top; }
th { background: #f4efe6; }
code { background:#f3f3f3; padding:1px 3px; border-radius:3px; font-size:9pt; }
pre { background:#f7f7f7; padding:8px; border-radius:4px; font-size:9pt; white-space:pre-wrap; }
blockquote { border-left: 3px solid #b3894a; margin: 8px 0; padding: 4px 10px; color:#444; background:#faf7f2; }
hr { border: none; border-top: 1px solid #ddd; margin: 16px 0; }
a { color: #14507a; text-decoration: none; }
strong { color:#111; }
li { margin: 2px 0; }
"""


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else src.rsplit(".", 1)[0] + ".pdf"
    md = open(src, encoding="utf-8").read()
    title = src.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    doc = f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>{html.escape(title)}</title><style>{CSS}</style></head><body>{convert(md)}</body></html>"
    tmp = "/workspace/tmp_md2pdf.html"
    open(tmp, "w", encoding="utf-8").write(doc)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page()
        pg.goto("file://" + tmp, wait_until="load")
        pg.pdf(path=dst, format="A4", print_background=True,
               margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
               display_header_footer=True,
               header_template="<div style='font-size:7px;color:#888;width:100%;text-align:right;padding-right:14mm'>프렌드인테리어 · 2026-12-17</div>",
               footer_template="<div style='font-size:7px;color:#888;width:100%;text-align:center'><span class='pageNumber'></span> / <span class='totalPages'></span></div>")
        b.close()
    print("saved", dst, os.path.getsize(dst))


if __name__ == "__main__":
    main()
