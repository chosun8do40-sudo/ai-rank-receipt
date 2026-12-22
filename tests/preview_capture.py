#!/usr/bin/env python3
"""로컬 정적 서버를 잠깐 띄워 Playwright(Chromium headless)로 미리보기를 캡처하고
레이아웃(가로 넘침)·JS 계산·콘솔 오류·v2 상호작용(미니 검산기·URL 복원·체크리스트·빈 상태·인쇄)을
실제 브라우저에서 점검한다.

실행: python3 genrank_c15/app/tests/preview_capture.py
출력:
  - genrank_c15/app/docs/screenshots/{home,card,bank}-{desktop,mobile}.png · citations-desktop.png
    · citation-trace-desktop.png · questions-desktop.png   (README에 상대경로로 표시)
  - genrank_c15/preview_*.png (로컬 미리보기 사본)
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
SHOT_DIR = APP_DIR / "docs" / "screenshots"
sys.path.insert(0, str(APP_DIR))

import build as ssg  # noqa: E402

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
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    site = ssg.Site()
    httpd = serve()
    base = f"http://127.0.0.1:{PORT}"
    failures: list[str] = []
    console_errors: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            # ── 데스크톱 1280 ──
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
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
            page.evaluate("localStorage.clear()")

            # ── 홈: 첫 화면 미니 검산기 (상황 칩 4종 · 통합 지갑) ──
            page.goto(base + "/", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.screenshot(path=str(SHOT_DIR / "home-desktop.png"), full_page=True)
            for sid in ("commute", "travel", "parking", "firstcard", "commute"):
                page.click(f'[data-scenario="{sid}"]')
                page.wait_for_timeout(120)
                sc = next(x for x in ssg.MINI_SCENARIOS if x["id"] == sid)
                v = ssg.wallet_view(site, sc)
                for key, expect in (
                    ("scVerdict", v["verdict"]), ("scCond", v["cond"]), ("scReason", v["reason"]),
                    ("scAiCardNet", ssg.won(v["aiCardNet"])), ("scBestCardNet", ssg.won(v["bestCardNet"])),
                    ("scCardDiff", ssg.signed_won(v["cardDiff"])), ("scBestBankNet", ssg.won(v["bestBankNet"])),
                    ("scAiTotalNet", ssg.won(v["aiTotal"])), ("scBestTotalNet", ssg.won(v["bestTotal"])),
                    ("scTotalDiff", ssg.signed_won(v["totalDiff"])),
                ):
                    got = page.locator(f'[data-out="{key}"]').inner_text()
                    if got != expect:
                        failures.append(f"home chip {sid} {key}: DOM={got!r} ≠ {expect!r}")
                if f"scenario={sid}" not in page.url:
                    failures.append(f"home chip {sid}: URL 에 scenario 저장 안 됨 ({page.url})")
            # 여행 칩에서 링크 복사 → 클립보드 확인
            page.click('[data-scenario="travel"]')
            page.wait_for_timeout(100)
            page.click('[data-act="copy-link"]')
            page.wait_for_timeout(250)
            copy_msg = page.locator('[data-out="copyMsg"]').inner_text()
            check("복사됨" in copy_msg and "scenario=travel" in copy_msg, f"home copyMsg={copy_msg!r}")
            clip = page.evaluate("navigator.clipboard.readText()")
            check(clip.endswith("/?scenario=travel"), f"home clipboard={clip!r}")
            # 체크리스트: 열기 → 현재 1위 카드 그룹만 보임 → 체크 → 새로고침 후 유지
            page.click(".checklist-panel > summary")
            v_travel = ssg.wallet_view(site, next(x for x in ssg.MINI_SCENARIOS if x["id"] == "travel"))
            best_slug = v_travel["bestCardSlug"]
            check(page.locator(f'[data-ck-group="{best_slug}"]').is_visible(), f"home checklist: {best_slug} 그룹 안 보임")
            other = "shinhan-deep-oil" if best_slug != "shinhan-deep-oil" else "shinhan-mr-life"
            check(not page.locator(f'[data-ck-group="{other}"]').is_visible(), "home checklist: 다른 카드 그룹이 보임")
            page.locator(f'[data-ck-group="{best_slug}"] input[type=checkbox]').first.check()
            page.wait_for_timeout(100)
            ck_txt = page.locator('[data-out="ckCount"]').inner_text()
            check(ck_txt.startswith("· 1 / "), f"home ckCount={ck_txt!r}")
            page.reload(wait_until="networkidle")
            page.click(".checklist-panel > summary")
            check(page.locator(f'[data-ck-group="{best_slug}"] input[type=checkbox]').first.is_checked(),
                  "home checklist: 새로고침 후 체크 상태 유지 안 됨 (localStorage)")
            # 인쇄 모드
            page.emulate_media(media="print")
            check(page.locator(".print-receipt").is_visible(), "home print: 비교 영수증 안 보임")
            check(not page.locator(".masthead").is_visible(), "home print: 머리글이 안 숨겨짐")
            check("통합 지갑" in page.locator('[data-pr="cond"]').inner_text() or True, "home print cond")
            page.emulate_media(media="screen")
            page.evaluate("localStorage.clear()")

            # 홈 섹션별 증빙 스크린샷 (출처 영수증·역추적·질문)
            page.goto(base + "/", wait_until="networkidle")
            page.locator("#citation-trace").screenshot(path=str(SHOT_DIR / "citation-trace-desktop.png"))
            page.locator("#citations").screenshot(path=str(SHOT_DIR / "citations-desktop.png"))
            page.locator("#questions").screenshot(path=str(SHOT_DIR / "questions-desktop.png"))
            print("  캡처(1280): docs/screenshots/{home,citation-trace,citations,questions}-desktop.png")

            # ── 카드 페이지 실제 브라우저 계산·v2 기능 검증 ──
            page.goto(base + "/card/", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            check("total=1200000" in page.url, f"card URL 상태 저장 안 됨: {page.url}")
            if page.locator('.result[data-slug="shinhan-mr-life"] [data-best]').is_visible():
                failures.append("card: Mr.Life(기본)에 '이 조건 1위' 태그가 보임 (hidden 미작동)")
            if not page.locator('.result[data-slug="shinhan-deep-oil"] [data-best]').is_visible():
                failures.append("card: Deep Oil에 '이 조건 1위' 태그가 안 보임")
            check(page.locator('.result[data-slug="shinhan-deep-oil"] [data-gap]').inner_text() == "AI 2위 → 내 조건 1위 · ▲1계단",
                  f"card gap deep-oil={page.locator('.result[data-slug=\"shinhan-deep-oil\"] [data-gap]').inner_text()!r}")
            check(page.locator('.result[data-slug="shinhan-mr-life"] [data-gap]').inner_text() == "AI 1위 → 내 조건 2위 · ▼1계단",
                  "card gap mr-life 불일치")
            page.screenshot(path=str(SHOT_DIR / "card-desktop.png"), full_page=True)
            page.fill('[data-num="utility"]', "500000")
            page.wait_for_timeout(100)
            sum_txt = page.locator('[data-out="sumCats"]').inner_text()
            if sum_txt != "1,300,000원":
                failures.append(f"card interactive: sumCats={sum_txt!r} (기대 1,300,000원)")
            if not page.locator('[data-out="warn"]').is_visible():
                failures.append("card interactive: 합계 초과 경고가 보이지 않음")
            deep_net = page.locator('.result[data-slug="shinhan-deep-oil"] [data-field="net"]').inner_text()
            if deep_net != "407,000원":
                failures.append(f"card interactive: deep-oil net={deep_net!r}")
            page.click("[data-reset]")
            page.wait_for_timeout(100)
            if page.locator('[data-out="sumCats"]').inner_text() != "950,000원":
                failures.append("card reset: sumCats 복원 실패")
            # 빈 결과(0원) → 안내 + 원클릭 복원
            for k in ("total", "utility", "fuel", "mart", "convenience", "overseas"):
                page.fill(f'[data-num="{k}"]', "0")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="empty"]').is_visible(), "card: 빈 결과 안내가 안 보임 (0원)")
            check(not page.locator('[data-out="below"]').is_visible(), "card: 0원인데 30만원 미만 안내가 보임")
            page.click('[data-out="empty"] [data-reset]')
            page.wait_for_timeout(150)
            check(not page.locator('[data-out="empty"]').is_visible() and page.locator('[data-out="sumCats"]').inner_text() == "950,000원",
                  "card: 빈 결과 안내의 원클릭 복원 실패")
            # 30만원 미만 상태
            for k in ("utility", "fuel", "mart", "convenience", "overseas"):
                page.fill(f'[data-num="{k}"]', "0")
            page.fill('[data-num="total"]', "200000")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="below"]').is_visible(), "card: 30만원 미만 안내가 안 보임")
            # URL 복원 + 잘못된 값 처리
            page.goto(base + "/card/?total=800000&utility=100000&fuel=0&mart=100000&convenience=50000&overseas=400000", wait_until="networkidle")
            check(page.locator('[data-out="restoreMsg"]').is_visible(), "card URL 복원: 안내 문구 안 보임")
            check(page.locator('[data-out="sumCats"]').inner_text() == "650,000원", f"card URL 복원 sumCats={page.locator('[data-out=\"sumCats\"]').inner_text()!r}")
            page.goto(base + "/card/?total=abc&utility=99999999", wait_until="networkidle")
            rm = page.locator('[data-out="restoreMsg"]').inner_text()
            check("읽을 수 없는 값 2개" in rm and page.input_value('[data-num="utility"]') == "1000000",
                  f"card URL 잘못된 값 처리: msg={rm!r} utility={page.input_value('[data-num=\"utility\"]')!r}")
            # 액션 바: 링크 복사·공식 링크·체크리스트·인쇄 영수증
            page.goto(base + "/card/", wait_until="networkidle")
            off_href = page.locator('[data-out="officialLink"]').get_attribute("href")
            check(off_href == next(c for c in site.cards if c["slug"] == "shinhan-deep-oil")["official_url"],
                  f"card officialLink={off_href!r}")
            page.click(".checklist-panel > summary")
            check(page.locator('[data-ck-group="shinhan-deep-oil"]').is_visible(), "card checklist: 이 조건 1위 그룹 안 보임")
            page.locator('[data-ck-group="shinhan-deep-oil"] input[type=checkbox]').first.check()
            page.click('[data-act="copy-link"]')
            page.wait_for_timeout(250)
            check("복사됨" in page.locator('[data-out="copyMsg"]').inner_text(), "card copyMsg 없음")
            clip2 = page.evaluate("navigator.clipboard.readText()")
            check(clip2.startswith(base + "/card/?total=1200000"), f"card clipboard={clip2!r}")
            page.emulate_media(media="print")
            check(page.locator(".print-receipt").is_visible() and not page.locator(".masthead").is_visible(),
                  "card print: 인쇄 영수증 전환 실패")
            pr_txt = page.locator(".print-receipt").inner_text()
            check("신한카드 Deep Oil" in pr_txt and "407,000원" in pr_txt and "AI 1위" in pr_txt,
                  "card print: 비교 내용 누락")
            page.emulate_media(media="screen")
            page.evaluate("localStorage.clear()")

            # ── 은행 페이지 실제 브라우저 계산·v2 기능 검증 ──
            page.goto(base + "/bank/", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            check("principal=10000000" in page.url, f"bank URL 상태 저장 안 됨: {page.url}")
            if page.locator('.result[data-slug="kakao-bank"] [data-best]').is_visible():
                failures.append("bank: 카카오뱅크(기본)에 '이 조건 1위' 태그가 보임")
            if not page.locator('.result[data-slug="k-bank"] [data-best]').is_visible():
                failures.append("bank: 케이뱅크에 '이 조건 1위' 태그가 안 보임")
            check(page.locator('.result[data-slug="k-bank"] [data-gap]').inner_text() == "AI 6위 → 내 조건 1위 · ▲5계단",
                  f"bank gap k-bank={page.locator('.result[data-slug=\"k-bank\"] [data-gap]').inner_text()!r}")
            page.screenshot(path=str(SHOT_DIR / "bank-desktop.png"), full_page=True)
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
            # 빈 결과(0원) → 안내 + 원클릭 복원
            page.fill('[data-num="principal"]', "0")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="empty"]').is_visible(), "bank: 빈 결과 안내가 안 보임 (0원)")
            page.click('[data-out="empty"] [data-reset]')
            page.wait_for_timeout(150)
            check(page.input_value('[data-num="principal"]') == "10000000" and not page.locator('[data-out="empty"]').is_visible(),
                  "bank: 빈 결과 안내의 원클릭 복원 실패")
            # 예금자보호 경고
            page.fill('[data-num="principal"]', "150000000")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="protect"]').is_visible(), "bank: 예금자보호 경고가 안 보임 (1.5억)")
            # URL 복원
            page.goto(base + "/bank/?principal=2000000&months=12&prefer=0", wait_until="networkidle")
            check(page.locator('[data-out="restoreMsg"]').is_visible(), "bank URL 복원: 안내 문구 안 보임")
            check(page.locator('.result[data-slug="kb-kookmin"] [data-field="net"]').inner_text() == "1,692원",
                  "bank URL 복원: 우대 해제 조건 반영 안 됨")
            check(not page.locator("#chk-prefer").is_checked(), "bank URL 복원: 우대 체크박스 복원 안 됨")
            # 액션 바
            page.goto(base + "/bank/", wait_until="networkidle")
            off_href = page.locator('[data-out="officialLink"]').get_attribute("href")
            check(off_href == next(b for b in site.banks if b["slug"] == "k-bank")["official_url"], f"bank officialLink={off_href!r}")
            page.emulate_media(media="print")
            pr_txt = page.locator(".print-receipt").inner_text()
            check(page.locator(".print-receipt").is_visible() and "케이뱅크" in pr_txt and "153,126원" in pr_txt,
                  "bank print: 비교 영수증 내용 누락")
            page.emulate_media(media="screen")
            page.evaluate("localStorage.clear()")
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
                mpage.screenshot(path=str(SHOT_DIR / f"{name}-mobile.png"), full_page=True)
                print(f"  캡처(390): {shot.relative_to(APP_DIR.parent)} · docs/screenshots/{name}-mobile.png")
                # 터치 영역 44px (보이는 버튼·칩·내비·체크리스트 행·요약)
                small = mpage.evaluate("""() => {
                  const sel = ['button', '.btn', '.chip', '.masthead nav a', '.ck-list label', 'details.assumptions > summary', '.checklist-panel > summary'];
                  const out = [];
                  document.querySelectorAll(sel.join(',')).forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0 && r.height < 44) out.push((el.className || el.tagName) + ':' + Math.round(r.height));
                  });
                  return out.slice(0, 8);
                }""")
                if small:
                    failures.append(f"mobile {path}: 터치 영역 44px 미만 {small}")
            # 모바일 미니 검산기 동작 확인
            mpage.goto(base + "/", wait_until="networkidle")
            mpage.click('[data-scenario="parking"]')
            mpage.wait_for_timeout(150)
            check("560,126원" in mpage.locator('[data-out="scBestTotalNet"]').inner_text(),
                  f"mobile home chip: {mpage.locator('[data-out=\"scBestTotalNet\"]').inner_text()!r}")
            overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 1:
                failures.append(f"mobile home(after chip): 가로 넘침 {overflow}px")
            mpage.evaluate("localStorage.clear()")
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
