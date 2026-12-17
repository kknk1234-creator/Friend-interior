#!/usr/bin/env python3
"""2차 성능 최적화 2단계: 이미지 반응형·WebP 최적화.

- 참조된 모든 사진에 대해 img/w/<name>-400.webp, <name>-800.webp 생성 (원본은 보존)
- <picture><source type="image/webp" srcset ...><img src="원본.jpg" data-webp="1"> 형태로 교체
  (WebP 미지원 브라우저는 원본 JPEG로 자연 폴백)
- width/height 누락 시 채우고, 화면 밖 이미지는 loading="lazy"
- 첫 화면 대표 이미지(hero)는 fetchpriority="high" + preload(imagesrcset)
- 제품 상세 이미지(pdtData의 img)도 800w WebP로 교체

실행: python3 tools/step2_images.py
"""
import glob
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = "img/w"
os.makedirs(OUT, exist_ok=True)

SIZES_FULL = "(max-width: 460px) 100vw, 390px"
SIZES_THUMB = "(max-width: 460px) 42vw, 180px"

made = {}


def variants(src):
    if src in made:
        return made[src]
    path = src.replace("./", "")
    if not os.path.exists(path):
        made[src] = None
        return None
    base = os.path.splitext(os.path.basename(path))[0]
    with Image.open(path) as im:
        w, h = im.size
        im = im.convert("RGB")
        out = []
        for target in (400, 800):
            if target == 800 and w < 700:
                continue
            tw = min(target, w)
            th = round(h * tw / w)
            rel = f"{OUT}/{base}-{tw}.webp"
            if not os.path.exists(rel):
                im.resize((tw, th), Image.LANCZOS).save(rel, "WEBP", quality=78, method=4)
            out.append((rel, tw))
    made[src] = {"variants": out, "w": w, "h": h}
    return made[src]


def build_picture(src, inner_attrs, sizes):
    v = variants(src)
    if not v:
        return None
    srcset = ", ".join(f"{p} {w}w" for p, w in v["variants"])
    attrs = re.sub(r"\s+", " ", inner_attrs).strip()
    attrs = re.sub(r'(?:^|\s)src(?:set)?="[^"]*"', "", attrs)
    attrs = re.sub(r'\ssizes="[^"]*"', "", attrs)
    if not re.search(r"\bwidth=", attrs):
        attrs += f' width="{v["w"]}"'
    if not re.search(r"\bheight=", attrs):
        attrs += f' height="{v["h"]}"'
    if not re.search(r"\bloading=", attrs) and "fetchpriority" not in attrs:
        attrs += ' loading="lazy"'
    return (f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="{src}" data-webp="1"{(" " + attrs) if attrs else ""}></picture>')


IMG_RE = re.compile(r"<img\b([^>]*)>", re.S)


def convert_html(path):
    html = open(path, encoding="utf-8").read()
    counter = {"n": 0}

    def sub_range(text, sizes):
        def rep(mm):
            attrs = mm.group(1)
            if "data-webp" in attrs:
                return mm.group(0)
            sm = re.search(r'src="([^"]+)"', attrs)
            if not sm or not sm.group(1).startswith(("img/", "./img/")) or "img/w/" in sm.group(1):
                return mm.group(0)
            pic = build_picture(sm.group(1), attrs, sizes)
            if pic:
                counter["n"] += 1
                return pic
            return mm.group(0)

        return IMG_RE.sub(rep, text)

    # 1) 갤러리 썸네일(작은 표시) 먼저 처리
    def gal_block(m):
        return sub_range(m.group(0), SIZES_THUMB)

    html = re.sub(r'<div class="case-gal">.*?</div>', gal_block, html, flags=re.S)
    # 2) 나머지 이미지
    html = sub_range(html, SIZES_FULL)

    # 3) hero preload + fetchpriority
    html = html.replace(
        '<link rel="preload" as="image" href="img/hero.jpg" fetchpriority="high">',
        '<link rel="preload" as="image" href="img/w/hero-800.webp" '
        'imagesrcset="img/w/hero-400.webp 400w, img/w/hero-800.webp 800w" '
        'imagesizes="(max-width: 460px) 100vw, 390px" type="image/webp" fetchpriority="high">')
    html = re.sub(r'(<img src="img/hero\.jpg"[^>]*?)(>)', r'\1 fetchpriority="high"\2', html)

    open(path, "w", encoding="utf-8").write(html)
    return counter["n"]


total = 0
for f in ["index.html"] + sorted(glob.glob("cases*.html")):
    c = convert_html(f)
    total += c
    print(f, c, "images")

# 4) 제품 상세 이미지 경로
html = open("index.html", encoding="utf-8").read()


def pdt_img(m):
    src = m.group(1)
    v = variants(src)
    if not v:
        return m.group(0)
    best = [p for p, w in v["variants"]]
    return f'"img": "{best[-1]}"'


html = re.sub(r'"img": "([^"]+)"', pdt_img, html)
open("index.html", "w", encoding="utf-8").write(html)

print("총 변환 이미지:", total, "| 생성 webp:", len(glob.glob(f"{OUT}/*.webp")))
print("webp 용량:", round(sum(os.path.getsize(p) for p in glob.glob(f"{OUT}/*.webp")) / 1024 / 1024, 1), "MB")
