#!/usr/bin/env python3
"""모든 HTML 페이지에 전환 추적 설정·스크립트를 넣는다(멱등).

- <head> 에 window.FI_CONFIG (GA4 측정 ID 자리) 삽입
- </body> 직전에 analytics.js(defer) 삽입
사용: python3 tools/apply_tracking.py [파일...]  (인자 없으면 루트 *.html)
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

CONFIG = ('<script>/* GA4 측정 ID: 발급 후 아래 ga4Id 에 "G-..." 를 넣으면 수집이 시작됩니다. '
          '비워 두면 dataLayer(Mock)에만 쌓입니다. */\n'
          'window.FI_CONFIG = { ga4Id: "", clarityId: "" };</script>')
ANALYTICS = '<script src="analytics.js" defer></script>'


def patch(path):
    s = open(path, encoding="utf-8").read()
    changed = False
    if "FI_CONFIG" not in s:
        s = s.replace('<meta name="theme-color" content="#0A1422">',
                      '<meta name="theme-color" content="#0A1422">\n' + CONFIG, 1)
        changed = True
    if "analytics.js" not in s:
        s = s.replace('<script src="app.js" defer></script>',
                      '<script src="app.js" defer></script>\n' + ANALYTICS, 1)
        changed = True
    if changed:
        open(path, "w", encoding="utf-8").write(s)
    return changed


files = sys.argv[1:] or sorted(glob.glob("*.html"))
for f in files:
    print(("patched " if patch(f) else "skip    ") + f)
