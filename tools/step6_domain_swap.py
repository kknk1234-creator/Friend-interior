#!/usr/bin/env python3
"""독립 도메인 연결 시 사이트 내 절대 주소를 한 번에 교체한다.

- 대상: work/friend-interior-site/*.html, sitemap.xml, robots.txt
- 기본은 미리보기(--dry)이고, --apply 를 줘야 파일을 쓴다.
- 바꾸는 것: https://kknk1234-creator.github.io/Friend-interior  →  https://새도메인
  (canonical, og:url, JSON-LD url, sitemap loc, robots Sitemap, 그리고 남아 있는 절대 주소)
- rel=canonical 이 페이지별로 자기 주소를 가리키던 규칙은 그대로 유지된다(접두사만 치환).

사용:
  python3 tools/step6_domain_swap.py friendinterior.kr --dry     # 미리보기
  python3 tools/step6_domain_swap.py friendinterior.kr --apply   # 실제 반영(그 뒤 tools/deploy.sh)
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "https://kknk1234-creator.github.io/Friend-interior"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    host = sys.argv[1].strip().rstrip("/")
    apply_ = "--apply" in sys.argv
    if host.startswith("http"):
        print("도메인만 주세요. 예: friendinterior.kr")
        return 2
    new = f"https://{host}"
    files = sorted(glob.glob(os.path.join(ROOT, "*.html"))) + \
            [os.path.join(ROOT, "sitemap.xml"), os.path.join(ROOT, "robots.txt")]
    total = 0
    for p in files:
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        n = s.count("kknk1234-creator.github.io/Friend-interior")
        m = s.count("kknk1234-creator.github.io")
        if not n and not m:
            continue
        print(f"{os.path.basename(p):22s} 경로 포함 {n:3d}곳 · 호스트 단독 {m-n:3d}곳")
        total += n
        if apply_:
            s = s.replace(OLD, new)
            # 남은 호스트 단독 표기(예: 루트 경로 없는 링크)도 함께 정리
            s = s.replace("https://kknk1234-creator.github.io", new)
            open(p, "w", encoding="utf-8").write(s)
    print(f"\n{'적용 완료' if apply_ else '미리보기(파일 쓰지 않음)'} — 경로 치환 대상 {total}곳")
    if apply_:
        print("다음: python3 tools/step6_domain_swap.py --check 후 tools/deploy.sh")
    return 0


if __name__ == "__main__":
    sys.exit(main())
