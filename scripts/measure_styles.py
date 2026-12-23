#!/usr/bin/env python3
"""Playwright Chromium getComputedStyle 실측 — README·docs/design-notes.md 의 디자인 근거 표 생성.

로컬 dist/ 를 잠깐 서빙해 홈·카드·은행·근거 데이터 페이지의 핵심 요소
(body, h1, .receipt, .btn-primary, .chip, input, table …)의 실제 계산 스타일을 읽는다.

출력:
  genrank_c15/app/docs/style-measurements.json  (원본)
  genrank_c15/app/docs/style-measurements.md    (마크다운 표)

실행: python3 genrank_c15/app/scripts/measure_styles.py
(Playwright Chromium 필요: python3 -m playwright install chromium)
"""
from __future__ import annotations

import functools
import http.server
import json
import socketserver
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

APP_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = APP_DIR / "dist"
DOCS_DIR = APP_DIR / "docs"
PORT = 8023

# (페이지 경로, 라벨, CSS 선택자)
TARGETS = [
    ("/", "본문 body", "body"),
    ("/", "페이지 제목 h1", "h1"),
    ("/", "핵심 결론 영수증 .receipt", ".receipt"),
    ("/", "10초 진단 게임 박스 .diagnosis", ".diagnosis"),
    ("/", "진단 선택 버튼 .dx-opt", ".dx-opt"),
    ("/", "순수 API v2 영수증 .api-only", ".api-only"),
    ("/", "주요 버튼 .btn--primary", ".btn--primary"),
    ("/", "저장·비교 버튼 .btn--secondary.btn--sm", '[data-act="save-cond"]'),
    ("/", "상황 칩 .chip", ".chip--situation"),
    ("/", "실행 액션 바 .action-bar--steps", ".action-bar--steps"),
    ("/", "데이터 출처 캡션 .api-map", ".api-map"),
    ("/", "전환 선택 select", "select[data-cur-card]"),
    ("/card/", "숫자 입력 input[type=number]", 'input[type="number"]'),
    ("/bias/", "데이터 표 table.data-table", "table.data-table"),
]

PROPS = ["fontFamily", "fontSize", "fontWeight", "lineHeight", "color", "backgroundColor",
         "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "borderRadius",
         "minHeight", "display"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(DIST_DIR))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


JS_MEASURE = """(sel) => {
  const els = Array.from(document.querySelectorAll(sel));
  let el = null;
  for (const e of els) {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) { el = e; break; }
  }
  if (!el && els.length) el = els[0];
  if (!el) return null;
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  const out = {};
  for (const p of %s) out[p] = cs[p];
  out.rect = { w: Math.round(r.width), h: Math.round(r.height) };
  out.textSample = (el.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 60);
  return out;
}""" % json.dumps(PROPS)


def px(v: str) -> str:
    return v.replace("px", "").strip() if v else v


def short_family(v: str) -> str:
    parts = [p.strip().strip('"') for p in v.split(",")]
    if len(parts) <= 2:
        return ", ".join(parts)
    return f"{parts[0]} … {parts[-1]}"


def main() -> int:
    if not (DIST_DIR / "index.html").exists():
        raise SystemExit("dist 가 없습니다. build.py 를 먼저 실행하세요.")
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    httpd = serve()
    base = f"http://127.0.0.1:{PORT}"
    rows: list[dict] = []
    overflow: dict[str, dict] = {}
    browser_version = ""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser_version = browser.version
            for view, width, height, mobile in (("desktop", 1280, 900, False), ("mobile", 390, 844, True)):
                ctx = browser.new_context(viewport={"width": width, "height": height},
                                          device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
                page = ctx.new_page()
                for path in sorted({t[0] for t in TARGETS}):
                    page.goto(base + path, wait_until="networkidle")
                    ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    overflow.setdefault(path, {})[view] = ov
                for path, label, sel in TARGETS:
                    page.goto(base + path, wait_until="networkidle")
                    m = page.evaluate(JS_MEASURE, sel)
                    if not m:
                        continue
                    rows.append({
                        "page": path, "label": label, "selector": sel, "viewport": view, "width": width,
                        "fontFamily": m["fontFamily"], "fontSize": m["fontSize"], "fontWeight": m["fontWeight"],
                        "lineHeight": m["lineHeight"], "color": m["color"], "backgroundColor": m["backgroundColor"],
                        "padding": f'{px(m["paddingTop"])} {px(m["paddingRight"])} {px(m["paddingBottom"])} {px(m["paddingLeft"])}',
                        "borderRadius": m["borderRadius"], "minHeight": px(m["minHeight"]) if m["minHeight"] != "auto" else "auto",
                        "display": m["display"], "rect": m["rect"], "textSample": m["textSample"],
                    })
                ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    measured_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    data = {
        "measured_at": measured_at,
        "browser": f"Playwright Chromium headless {browser_version}",
        "viewports": {"desktop": 1280, "mobile": 390},
        "overflow_px": overflow,
        "rows": rows,
    }
    (DOCS_DIR / "style-measurements.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [
        f"> 실측 일시 {measured_at} · Playwright Chromium headless {browser_version} · 1280px / 390px · 원본 `docs/style-measurements.json`",
        "",
        "| 요소 | 선택자 | 뷰포트 | font-family | font-size | font-weight | line-height | color | background-color | padding | border-radius | min-height |",
        "|---|---|---|---:|---:|---:|---|---|---|---:|---:|---:|",
    ]
    for r in rows:
        vp = "1280px" if r["viewport"] == "desktop" else "390px"
        lines.append(
            f"| {r['label']} | `{r['selector']}` | {vp} | `{short_family(r['fontFamily'])}` | {r['fontSize']} | {r['fontWeight']} | {r['lineHeight']} | "
            f"`{r['color']}` | `{r['backgroundColor']}` | {r['padding']} | {r['borderRadius']} | {r['minHeight']} |"
        )
    lines += ["", "| 페이지 | 데스크톱 1280px 가로 넘침 | 모바일 390px 가로 넘침 |", "|---|---:|---:|"]
    for path in sorted(overflow):
        lines.append(f"| `{path}` | {overflow[path]['desktop']}px | {overflow[path]['mobile']}px |")
    (DOCS_DIR / "style-measurements.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\n저장: docs/style-measurements.json ({len(rows)}행) · docs/style-measurements.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
