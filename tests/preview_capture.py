#!/usr/bin/env python3
"""로컬 정적 서버를 잠깐 띄워 Playwright(Chromium headless)로 미리보기를 캡처하고
레이아웃(가로 넘침)·JS 계산·콘솔 오류를 실제 브라우저에서 점검한다.

실행: python3 genrank_c15/app/tests/preview_capture.py
출력: genrank_c15/preview_home.png, preview_card.png, preview_bank.png (+ *_mobile.png)
"""
from __future__ import annotations

import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

APP_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = APP_DIR / "dist"
OUT_DIR = APP_DIR.parent  # genrank_c15/

PORT = 8017

PAGES = [
    ("home", "/"),
    ("card", "/card/"),
    ("bank", "/bank/"),
    ("brand_card", "/brands/shinhan-mr-life/"),
    ("brand_bank", "/brands/kakao-bank/"),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(DIST_DIR))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def main() -> int:
    if not (DIST_DIR / "index.html").exists():
        raise SystemExit("dist 가 없습니다. build.py 를 먼저 실행하세요.")
    httpd = serve()
    base = f"http://127.0.0.1:{PORT}"
    failures: list[str] = []
    console_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            # ── 데스크톱 1280 ──
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("console", lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
            page.on("pageerror", lambda exc: console_errors.append(f"pageerror: {exc}"))

            for name, path in PAGES:
                page.goto(base + path, wait_until="networkidle")
                overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if overflow > 1:
                    failures.append(f"desktop {path}: 가로 넘침 {overflow}px")
                title = page.title()
                h1 = page.locator("h1").count()
                if h1 != 1:
                    failures.append(f"desktop {path}: h1 개수 {h1}")
                shot = OUT_DIR / f"preview_{name}.png"
                page.screenshot(path=str(shot), full_page=True)
                print(f"  캡처(1280): {shot.relative_to(APP_DIR.parent)}  ({title[:50]}…)")

            # ── 카드 페이지 실제 브라우저 계산 검증 ──
            page.goto(base + "/card/", wait_until="networkidle")
            if page.locator('.result[data-slug="shinhan-mr-life"] [data-best]').is_visible():
                failures.append("card: Mr.Life(기본)에 '이 조건 1위' 태그가 보임 (hidden 미작동)")
            if not page.locator('.result[data-slug="shinhan-deep-oil"] [data-best]').is_visible():
                failures.append("card: Deep Oil에 '이 조건 1위' 태그가 안 보임")
            page.fill('[data-num="utility"]', "500000")
            page.wait_for_timeout(100)
            sum_txt = page.locator('[data-out="sumCats"]').inner_text()
            if sum_txt != "1,300,000원":
                failures.append(f"card interactive: sumCats={sum_txt!r} (기대 1,300,000원)")
            warn_visible = page.locator('[data-out="warn"]').is_visible()
            if not warn_visible:
                failures.append("card interactive: 합계 초과 경고가 보이지 않음")
            # 결과 행 하나에서 deep-oil net 확인 (기본 시나리오 + utility 50만 → 407,000 유지? 실적 100만 → 한도 30만 → 주유 30,000+생활 5,000=35,000 → 연 420,000−13,000=407,000)
            deep_net = page.locator('.result[data-slug="shinhan-deep-oil"] [data-field="net"]').inner_text()
            if deep_net != "407,000원":
                failures.append(f"card interactive: deep-oil net={deep_net!r}")
            page.click("[data-reset]")
            page.wait_for_timeout(100)
            if page.locator('[data-out="sumCats"]').inner_text() != "950,000원":
                failures.append("card reset: sumCats 복원 실패")
            page.screenshot(path=str(OUT_DIR / "preview_card.png"), full_page=True)

            # ── 은행 페이지 실제 브라우저 계산 검증 ──
            page.goto(base + "/bank/", wait_until="networkidle")
            if page.locator('.result[data-slug="kakao-bank"] [data-best]').is_visible():
                failures.append("bank: 카카오뱅크(기본)에 '이 조건 1위' 태그가 보임")
            if not page.locator('.result[data-slug="k-bank"] [data-best]').is_visible():
                failures.append("bank: 케이뱅크에 '이 조건 1위' 태그가 안 보임")
            page.click('[data-principal="2000000"]')
            page.wait_for_timeout(100)
            kb_net = page.locator('.result[data-slug="kb-kookmin"] [data-field="net"]').inner_text()
            if kb_net != "67,680원":
                failures.append(f"bank interactive: KB 200만 세후={kb_net!r} (기대 67,680원)")
            page.uncheck("#chk-prefer")
            page.wait_for_timeout(100)
            kb_net2 = page.locator('.result[data-slug="kb-kookmin"] [data-field="net"]').inner_text()
            if kb_net2 != "1,692원":
                failures.append(f"bank interactive: KB 200만 우대 미충족 세후={kb_net2!r} (기대 1,692원)")
            page.click("[data-reset]")
            page.wait_for_timeout(100)
            if page.locator('.result[data-slug="k-bank"] [data-field="net"]').inner_text() != "153,126원":
                failures.append("bank reset: 케이뱅크 세후 복원 실패")
            shot = OUT_DIR / "preview_bank.png"
            page.screenshot(path=str(shot), full_page=True)
            ctx.close()

            # ── 모바일 390 ──
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mpage = mctx.new_page()
            mpage.on("console", lambda msg: console_errors.append(f"mobile console.{msg.type}: {msg.text}") if msg.type == "error" else None)
            mpage.on("pageerror", lambda exc: console_errors.append(f"mobile pageerror: {exc}"))
            for name, path in [("home", "/"), ("card", "/card/"), ("bank", "/bank/")]:
                mpage.goto(base + path, wait_until="networkidle")
                overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if overflow > 1:
                    failures.append(f"mobile {path}: 가로 넘침 {overflow}px")
                shot = OUT_DIR / f"preview_{name}_mobile.png"
                mpage.screenshot(path=str(shot), full_page=True)
                print(f"  캡처(390): {shot.relative_to(APP_DIR.parent)}")
            mctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if console_errors:
        failures.extend(console_errors)
    if failures:
        print("FAILURES:")
        for f in failures:
            print("  -", f)
        return 1
    print("PREVIEW CAPTURE + BROWSER CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
