#!/usr/bin/env python3
"""로컬 정적 서버를 잠깐 띄워 Playwright(Chromium headless)로 미리보기를 캡처하고
레이아웃(가로 넘침)·JS 계산·콘솔 오류·상호작용·인쇄 모드·CSV/JSON 내보내기를 점검한다.

v3: 16페이지 × (데스크톱 1280px / 모바일 390px) 전수 감사를 돌려
docs/design-audit.json 에 실측 결과(가로 넘침 px·콘솔 오류·터치 타깃 최소 px·인쇄 모드)를 남긴다.

실행: python3 genrank_c15/app/tests/preview_capture.py
출력:
  - genrank_c15/app/docs/screenshots/{home,card,bank,bias}-{desktop,mobile}.png
    · citation-trace-desktop.png · citations-desktop.png · questions-desktop.png  (README에 상대경로로 표시)
  - genrank_c15/app/docs/design-audit.json
  - genrank_c15/preview_*.png (로컬 미리보기 사본)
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
OUT_DIR = APP_DIR.parent  # genrank_c15/
SHOT_DIR = APP_DIR / "docs" / "screenshots"
AUDIT_PATH = APP_DIR / "docs" / "design-audit.json"
sys.path.insert(0, str(APP_DIR))

import build as ssg  # noqa: E402

PORT = 8017

TOUCH_SELECTORS = (
    "button, .btn, .chip, .masthead nav a, .masthead .brand, .ck-list label, "
    "details.assumptions > summary, .checklist-panel > summary, .brand-list a, "
    ".result-links a, .link-list li a, .q-list a, .pager a"
)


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
    all_pages: list[tuple[str, str]] = [
        ("home", "/"), ("card", "/card/"), ("bank", "/bank/"), ("bias", "/bias/"),
    ]
    for it in site.cards:
        all_pages.append((f"brand_{it['slug']}", f"/brands/{it['slug']}/"))
    for it in site.banks:
        all_pages.append((f"brand_{it['slug']}", f"/brands/{it['slug']}/"))
    if len(all_pages) != 16:
        raise SystemExit(f"페이지 수가 16이 아닙니다: {len(all_pages)}")

    desktop_shots = {"/": "home-desktop.png", "/card/": "card-desktop.png",
                     "/bank/": "bank-desktop.png", "/bias/": "bias-desktop.png"}
    mobile_shots = {"/": "home-mobile.png", "/card/": "card-mobile.png",
                    "/bank/": "bank-mobile.png", "/bias/": "bias-mobile.png"}
    preview_names = {"/": "home", "/card/": "card", "/bank/": "bank", "/bias/": "bias",
                     "/brands/shinhan-mr-life/": "brand_card", "/brands/kakao-bank/": "brand_bank"}

    httpd = serve()
    base = f"http://127.0.0.1:{PORT}"
    failures: list[str] = []
    console_errors: list[str] = []
    audit_rows: list[dict] = []
    print_checks: list[dict] = []
    export_checks: list[dict] = []
    browser_version = ""

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)

    def touch_min(page) -> tuple[int | None, list[str]]:
        return page.evaluate(
            """(sel) => {
              const out = [];
              let min = null;
              document.querySelectorAll(sel).forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.width > 0 && r.height > 0) {
                  const h = Math.round(r.height);
                  if (min === null || h < min) min = h;
                  if (h < 44) out.push(((el.className && String(el.className)) || el.tagName) + ':' + h);
                }
              });
              return [min, out.slice(0, 10)];
            }""",
            TOUCH_SELECTORS,
        )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser_version = browser.version

            # ── 데스크톱 1280: 16페이지 전수 감사 ──
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
            page = ctx.new_page()
            page.on("console", lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
            page.on("pageerror", lambda exc: console_errors.append(f"pageerror: {exc}"))

            for name, path in all_pages:
                before = len(console_errors)
                page.goto(base + path, wait_until="networkidle")
                overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if overflow > 1:
                    failures.append(f"desktop {path}: 가로 넘침 {overflow}px")
                title = page.title()
                h1 = page.locator("h1").count()
                if h1 != 1:
                    failures.append(f"desktop {path}: h1 개수 {h1}")
                og = page.locator('meta[property="og:image"]').get_attribute("content") or ""
                if "/og/og-" not in og or not og.endswith(".png"):
                    failures.append(f"desktop {path}: 페이지별 og:image 가 아님 ({og})")
                audit_rows.append({
                    "path": path, "title": title, "viewport": "desktop", "width": 1280,
                    "h1": h1, "overflow_px": overflow, "console_errors": len(console_errors) - before,
                    "min_touch_px": None, "og_image": og,
                })
                if path in desktop_shots:
                    page.screenshot(path=str(SHOT_DIR / desktop_shots[path]), full_page=True)
                if path in preview_names:
                    page.screenshot(path=str(OUT_DIR / f"preview_{preview_names[path]}.png"), full_page=True)
                print(f"  감사(1280): {path:<40} overflow={overflow}px  ({title[:44]}…)")
            page.evaluate("localStorage.clear()")

            # ── 홈: 첫 화면 미니 검산기 (상황 칩 4종 · 통합 지갑) ──
            page.goto(base + "/", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.screenshot(path=str(SHOT_DIR / "home-desktop.png"), full_page=True)
            page.locator("#loss-receipt .receipt").screenshot(path=str(SHOT_DIR / "receipt-desktop.png"))
            page.locator("#switch").screenshot(path=str(SHOT_DIR / "switch-desktop.png"))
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
                    got = page.locator(f'[data-out="{key}"]').text_content()
                    if got != expect:
                        failures.append(f"home chip {sid} {key}: DOM={got!r} ≠ {expect!r}")
                if f"scenario={sid}" not in page.url:
                    failures.append(f"home chip {sid}: URL 에 scenario 저장 안 됨 ({page.url})")
            page.click('[data-scenario="travel"]')
            page.wait_for_timeout(100)
            page.click('[data-act="copy-link"]')
            page.wait_for_timeout(250)
            copy_msg = page.locator('[data-out="copyMsg"]').inner_text()
            check("복사됨" in copy_msg and "scenario=travel" in copy_msg and "curCard=" in copy_msg, f"home copyMsg={copy_msg!r}")
            clip = page.evaluate("navigator.clipboard.readText()")
            check(clip == base + "/?scenario=travel&curCard=shinhan-mr-life&curBank=kakao-bank", f"home clipboard={clip!r}")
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
            page.emulate_media(media="print")
            check(page.locator(".print-receipt").is_visible(), "home print: 비교 영수증 안 보임")
            check(not page.locator(".masthead").is_visible(), "home print: 머리글이 안 숨겨짐")
            print_checks.append({"path": "/", "receipt_visible": page.locator(".print-receipt").is_visible(),
                                 "masthead_hidden": not page.locator(".masthead").is_visible(),
                                 "content_visible": page.locator(".print-receipt").is_visible()})
            page.emulate_media(media="screen")
            page.evaluate("localStorage.clear()")

            page.goto(base + "/", wait_until="networkidle")
            # v4 — 이번 주 변동 배너 · AI 오추천 손실액 영수증 · 12개월 곡선 SVG · 갈아타기 손익분기점 계산기
            check("20.7점 스윙" in page.locator(".week-banner").inner_text(), "home week-banner: 20.7점 스윙 문구 없음")
            check("D-8" in page.locator(".week-banner").inner_text(), "home week-banner: D-8 없음")
            check("+185,846원" in page.locator("[data-out=\"receiptLoss\"]").inner_text(), "home receiptLoss != +185,846원")
            check(page.locator("#loss-receipt svg.curve-svg polyline").count() == 2, "home receipt: 인라인 SVG 폴리라인 2개 아님")
            check("흑자 전환 1개월" in (page.locator("#loss-receipt svg.curve-svg").text_content() or ""), "home receipt svg: 흑자 전환 표시 없음")
            sw_default = page.locator('[data-out="swBreak"]').inner_text()
            check("1개월째부터 흑자 전환" in sw_default and "+185,846원" in sw_default, f"home swBreak default={sw_default!r}")
            page.select_option('[data-cur-card]', "samsung-mileage-platinum")
            page.select_option('[data-cur-bank]', "kb-kookmin")
            page.wait_for_timeout(150)
            sw_sel = page.locator('[data-out="swBreak"]').inner_text()
            check("1개월째부터 흑자 전환" in sw_sel and "+360,678원" in sw_sel, f"home swBreak samsung/kb={sw_sel!r}")
            sw_v = page.locator('[data-out="swVerdict"]').inner_text()
            check("199,448원" in sw_v and "560,126원" in sw_v and "+360,678원" in sw_v, f"home swVerdict samsung/kb={sw_v!r}")
            check(page.locator("[data-sw-chart] svg.curve-svg polyline").count() == 2, "home sw chart: select 변경 후 SVG 폴리라인 2개 아님")
            page.select_option('[data-cur-card]', "shinhan-deep-oil")
            page.select_option('[data-cur-bank]', "k-bank")
            page.wait_for_timeout(150)
            sw_same = page.locator('[data-out="swBreak"]').inner_text()
            check("이미 이 조건 1위 상품을 쓰고 있습니다" in sw_same and "0원" in sw_same, f"home swBreak same-best={sw_same!r}")
            check("0원입니다" in page.locator('[data-out="swVerdict"]').inner_text(), "home swVerdict same-best 문구 없음")
            overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 1:
                failures.append(f"desktop home(after switch select): 가로 넘침 {overflow}px")

            # ── v5 — 영수증 내부 '지금 할 일 3단계'·입력값 요약 줄·내 조건 주간 변화·단일 카드 계산기 아님 강조 ──
            page.goto(base + "/", wait_until="networkidle")
            rc = page.locator("#loss-receipt .receipt")
            check(page.locator("#loss-receipt .receipt [data-action-bar=\"home\"]").count() == 1,
                  "home v5: 지금 할 일 3단계 바가 .receipt 내부에 없음")
            check(page.locator("#loss-receipt .receipt .step-no").count() >= 3, "home v5: step-no 3단계 없음")
            bar_top = page.locator('#loss-receipt .receipt [data-action-bar="home"]').evaluate(
                "e => Math.round(e.getBoundingClientRect().top + window.scrollY)")
            check(bar_top < 900, f"home v5: 지금 할 일 3단계 바가 첫 화면(900px) 밖 (top={bar_top}px)")
            rc_txt0 = rc.inner_text()
            cond0 = ssg.receipt_cond_short(ssg.MINI_SCENARIOS[0])
            check(page.locator('[data-out="receiptCond"]').inner_text() == cond0,
                  f"home v5 receiptCond={page.locator('[data-out=\"receiptCond\"]').inner_text()!r} ≠ {cond0!r}")
            check("월 120만" in cond0 and "주유 30만" in cond0 and "목돈 1,000만" in cond0 and "우대 충족" in cond0,
                  f"home v5: 입력값 요약 형식이 예시와 다름: {cond0!r}")
            check("내 조건 기준 주간 변화" in rc_txt0 and "2026-51 → 2026-52 주간 변동" in rc_txt0 and "20.7점 스윙" in rc_txt0,
                  "home v5: 내 조건 기준 주간 변화 한 줄 없음")
            check("매주 월요일 새 측정 주 갱신" in rc_txt0 and "프로모션 D-8(2026-12-31 종료)" in rc_txt0,
                  "home v5: 다시 올 이유 한 줄 압축 문구 없음")
            check("단일 카드 계산기가 아니라" in rc_txt0, "home v5: 단일 카드 계산기 아님 강조 없음")
            v0 = ssg.wallet_view(site, ssg.MINI_SCENARIOS[0])
            best_card0 = next(c for c in site.cards if c["slug"] == v0["bestCardSlug"])
            best_bank0 = next(b for b in site.banks if b["slug"] == v0["bestBankSlug"])
            check(page.locator('[data-out="officialLink"]').get_attribute("href") == best_card0["official_url"],
                  "home v5: 공식 안내 링크가 내 조건 1위 카드가 아님")
            check(page.locator('[data-out="officialName"]').inner_text() == best_card0["display_name"],
                  "home v5: 공식 안내 카드 이름 불일치")
            page.click(".checklist-panel > summary")
            page.wait_for_timeout(100)
            check(page.locator(f'[data-ck-group="{best_card0["slug"]}"]').is_visible()
                  and page.locator(f'[data-ck-group="{best_bank0["slug"]}"]').is_visible(),
                  "home v5: 체크리스트에 카드·파킹통장 그룹이 함께 보이지 않음")
            # 상황 칩 변경 → 입력값 요약·손실액·공식 링크·체크리스트 즉시 갱신 + 주소 저장
            page.click('[data-scenario="travel"]')
            page.wait_for_timeout(150)
            sc_t = next(x for x in ssg.MINI_SCENARIOS if x["id"] == "travel")
            cond_t = ssg.receipt_cond_short(sc_t)
            check(page.locator('[data-out="receiptCond"]').inner_text() == cond_t,
                  f"home v5 travel receiptCond={page.locator('[data-out=\"receiptCond\"]').inner_text()!r} ≠ {cond_t!r}")
            v_t = ssg.wallet_view(site, sc_t)
            check(page.locator('[data-out="receiptLoss"]').inner_text() == ssg.signed_won(v_t["totalDiff"]),
                  "home v5: 칩 변경 후 receiptLoss 불일치")
            best_card_t = next(c for c in site.cards if c["slug"] == v_t["bestCardSlug"])
            best_bank_t = next(b for b in site.banks if b["slug"] == v_t["bestBankSlug"])
            check(page.locator('[data-out="officialLink"]').get_attribute("href") == best_card_t["official_url"],
                  "home v5: 칩 변경 후 공식 링크 미갱신")
            check(page.locator(f'[data-ck-group="{best_card_t["slug"]}"]').is_visible()
                  and page.locator(f'[data-ck-group="{best_bank_t["slug"]}"]').is_visible(),
                  "home v5: 칩 변경 후 체크리스트 그룹 미갱신")
            check("scenario=travel" in page.url and "curCard=shinhan-mr-life" in page.url, f"home v5: URL 쿼리 저장 안 됨 {page.url}")
            # select 변경 → 내 조건 요약(지금 그대로 vs 갈아타기) 즉시 갱신
            page.select_option('[data-cur-card]', "samsung-mileage-platinum")
            page.wait_for_timeout(150)
            now_txt = page.locator('[data-out="receiptNow"]').inner_text()
            check("삼성카드" in now_txt and "카카오뱅크 세이프박스" in now_txt, f"home v5: select 변경 후 receiptNow={now_txt!r}")
            check("curCard=samsung-mileage-platinum" in page.url, f"home v5: select URL 저장 안 됨 {page.url}")
            # URL 쿼리 복원 — scenario + curCard + curBank
            page.goto(base + "/?scenario=travel&curCard=samsung-mileage-platinum&curBank=kb-kookmin", wait_until="networkidle")
            check(page.input_value('[data-cur-card]') == "samsung-mileage-platinum" and page.input_value('[data-cur-bank]') == "kb-kookmin",
                  "home v5: URL select 복원 실패")
            check(page.locator('[data-out="receiptCond"]').inner_text() == cond_t, "home v5: URL scenario 복원 실패")

            # ── v7 — AI 1위 적중 성적표 초슬림 2줄 요약 (홈 .receipt 바로 아래 · 상세 표는 /bias/#ai-audit) ──
            page.goto(base + "/", wait_until="networkidle")
            audit_sec = page.locator('#loss-receipt [data-ai-audit]')
            check(audit_sec.count() == 1, "home v7: AI 1위 적중 요약 박스가 #loss-receipt 안에 없음")
            rec_box = page.locator('#loss-receipt .receipt').bounding_box()
            aud_box = audit_sec.bounding_box()
            check(rec_box and aud_box and aud_box["y"] >= rec_box["y"] + rec_box["height"] - 2,
                  f"home v7: 적중 요약 박스가 .receipt 바로 아래가 아님 ({rec_box} / {aud_box})")
            check(audit_sec.locator("table").count() == 0,
                  "home v7: 홈 적중 요약 박스에 상세 표가 남아 있음 (상세 표는 /bias/#ai-audit 로 분리)")
            check(audit_sec.locator("p.audit-line").count() == 2,
                  f"home v7: 적중 요약이 2줄이 아님 ({audit_sec.locator('p.audit-line').count()}줄)")
            aud_txt = audit_sec.inner_text()
            for needle in ("AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (16.7%)",
                           "AI 맹점 지수 1.17계단", "과대평가 1위 토스뱅크 통장(+2.50)",
                           "저평가 숨은 1위 케이뱅크 플러스박스(−3.75)", "평균 연 손실 100,439원", "상세 표 보기"):
                check(needle in aud_txt, f"home v7: 적중 요약 문구 누락 {needle!r}")
            check(audit_sec.locator('a[href="bias/#ai-audit"]').count() == 1,
                  "home v7: 상세 표 링크(bias/#ai-audit) 없음")
            check(bool(aud_box) and aud_box["height"] < 140,
                  f"home v7: 적중 요약 박스가 초슬림이 아님 (height={aud_box['height'] if aud_box else None}px)")
            check(page.locator("#faq .faq-item").count() == 3, "home v6: FAQ 항목 3개 아님")
            faq_txt = page.locator("#faq").inner_text()
            check("AI 1위 적중률" in faq_txt and "토스뱅크 통장" in faq_txt and "케이뱅크 플러스박스" in faq_txt,
                  "home v6: FAQ 내용 누락")

            # ── v8 — .receipt ledger 인라인 GenRank.com 링크 · 내 조건 저장·비교 · .ics 알림 내려받기 · 데이터 출처 분리 캡션 ──
            page.evaluate("localStorage.clear()")
            page.goto(base + "/", wait_until="networkidle")
            card_top1 = next(c for c in site.cards if c["rank"] == 1)
            bank_top1 = next(b for b in site.banks if b["rank"] == 1)
            check(page.locator('[data-out="rcAiCardLink"]').get_attribute("href") == card_top1["genrank_url"],
                  f"home v8: .receipt AI 카드 GenRank 링크 불일치 {page.locator('[data-out=\"rcAiCardLink\"]').get_attribute('href')!r}")
            check(page.locator('[data-out="rcAiBankLink"]').get_attribute("href") == bank_top1["genrank_url"],
                  "home v8: .receipt AI 은행 GenRank 링크 불일치")
            check(page.locator('[data-out="rcBestCardLink"]').get_attribute("href") == best_card0["genrank_url"],
                  "home v8: .receipt 이 조건 1위 카드 GenRank 링크 불일치")
            check(page.locator('[data-out="rcBestBankLink"]').get_attribute("href") == best_bank0["genrank_url"],
                  "home v8: .receipt 이 조건 1위 은행 GenRank 링크 불일치")
            check(page.locator('#loss-receipt .receipt .ledger a[data-out="rcAiCardLink"]').count() == 1,
                  "home v8: .receipt ledger 안 인라인 GenRank 링크가 아님")
            page.click('[data-scenario="travel"]')
            page.wait_for_timeout(150)
            best_card_t2 = next(c for c in site.cards if c["slug"] == v_t["bestCardSlug"])
            best_bank_t2 = next(b for b in site.banks if b["slug"] == v_t["bestBankSlug"])
            check(page.locator('[data-out="rcBestCardLink"]').get_attribute("href") == best_card_t2["genrank_url"]
                  and page.locator('[data-out="rcBestBankLink"]').get_attribute("href") == best_bank_t2["genrank_url"],
                  "home v8: 칩 변경 후 .receipt 인라인 GenRank 링크 미갱신")
            check(page.locator('#loss-receipt .receipt').inner_text().count("GenRank.com") >= 4,
                  "home v8: .receipt 안 GenRank.com 인라인 링크 4개 미만")
            page.click('[data-scenario="commute"]')
            page.wait_for_timeout(150)
            # 내 조건 저장·비교 (localStorage 스냅샷 → 변경 시 인라인 diff → 새로고침 유지 → 덮어쓰기/지우기)
            check(not page.locator('[data-out="condSaveBox"]').is_visible(), "home v8: 저장 전 condSaveBox 가 보임")
            page.click('[data-act="save-cond"]')
            page.wait_for_timeout(150)
            check(page.locator('[data-out="condSaveBox"]').is_visible(), "home v8: 저장 후 condSaveBox 안 보임")
            cmp_same = page.locator('[data-out="condCompare"]').inner_text()
            check("저장 조건과 지금 조건이 같습니다" in cmp_same and "185,846원" in cmp_same,
                  f"home v8: 저장 직후 compare={cmp_same!r}")
            saved_raw = page.evaluate("localStorage.getItem('genrank.c15.savedCondition.v1')")
            saved = json.loads(saved_raw) if saved_raw else {}
            check(saved.get("loss") == 185846 and saved.get("scenario") == "commute" and saved.get("bestTotal") == 560126,
                  f"home v8: localStorage 스냅샷 {saved!r}")
            page.click('[data-scenario="travel"]')
            page.wait_for_timeout(150)
            cmp_diff = page.locator('[data-out="condCompare"]').inner_text()
            v_travel2 = ssg.wallet_view(site, next(x for x in ssg.MINI_SCENARIOS if x["id"] == "travel"))
            expect_delta = ssg.signed_won(v_travel2["totalDiff"] - v0["totalDiff"])
            check(cmp_diff.startswith("저장 조건 대비 " + expect_delta + "/년"), f"home v8: diff 문구={cmp_diff!r}")
            check("AI 오추천 손실액 185,846원 → " in cmp_diff and "상황 자차 출퇴근 직장인 → 해외여행·직구 준비" in cmp_diff,
                  f"home v8: diff 상세={cmp_diff!r}")
            check("저장 시각" in page.locator('[data-out="condSavedAt"]').inner_text(), "home v8: 저장 시각 표시 없음")
            page.locator('#loss-receipt .receipt .action-bar').screenshot(path=str(SHOT_DIR / "cond-save-desktop.png"))
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="condSaveBox"]').is_visible(),
                  "home v8: 새로고침 후 저장 조건 비교가 유지되지 않음 (localStorage)")
            cmp_reload = page.locator('[data-out="condCompare"]').inner_text()
            check(cmp_reload.startswith("저장 조건 대비 " + expect_delta + "/년"), f"home v8: 새로고침 diff={cmp_reload!r}")
            page.click('[data-act="overwrite-cond"]')
            page.wait_for_timeout(150)
            cmp_over = page.locator('[data-out="condCompare"]').inner_text()
            check("저장 조건과 지금 조건이 같습니다" in cmp_over and ssg.won(v_travel2["totalDiff"]) in cmp_over,
                  f"home v8: 덮어쓰기 후 compare={cmp_over!r}")
            saved2 = json.loads(page.evaluate("localStorage.getItem('genrank.c15.savedCondition.v1')"))
            check(saved2.get("scenario") == "travel" and saved2.get("loss") == round(v_travel2["totalDiff"]),
                  f"home v8: 덮어쓰기 스냅샷 {saved2!r}")
            page.click('[data-act="clear-cond"]')
            page.wait_for_timeout(100)
            check(not page.locator('[data-out="condSaveBox"]').is_visible(), "home v8: 지우기 후 condSaveBox 가 남음")
            check(page.evaluate("localStorage.getItem('genrank.c15.savedCondition.v1')") is None,
                  "home v8: 지우기 후 localStorage 남음")
            check("지웠습니다" in page.locator('[data-out="condMsg"]').inner_text(), "home v8: 지우기 안내 없음")
            # .ics 알림 일정 내려받기 (실제 파일 내용 검증)
            with page.expect_download() as dl_info:
                page.click('[data-act="download-ics"]')
            dl_ics = dl_info.value
            check(dl_ics.suggested_filename == "genrank-c15-reminders.ics", f"home v8: ics 파일명 {dl_ics.suggested_filename!r}")
            ics_path = dl_ics.path()
            ics_raw = Path(ics_path).read_bytes() if ics_path else b""
            ics_txt = ics_raw.decode("utf-8")
            check(ics_txt.startswith("BEGIN:VCALENDAR\r\n") and ics_txt.rstrip().endswith("END:VCALENDAR"),
                  f"home v8: ics VCALENDAR 구조 오류 {ics_txt[:60]!r}")
            for needle in ("VERSION:2.0", "PRODID:", "DTSTAMP:20261223T000000Z",
                           "DTSTART;VALUE=DATE:20261231", "DTEND;VALUE=DATE:20270101",
                           "SUMMARY:프로모션 종료", "DTSTART:20261228T000000Z", "DTEND:20261228T003000Z",
                           "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270111T145959Z",
                           "SUMMARY:GenRank 새 측정 주 점검", "BEGIN:VALARM", "TRIGGER:-P1D", "TRIGGER:PT0M",
                           "https://chosun8do40-sudo.github.io/ai-rank-receipt/"):
                check(needle in ics_txt, f"home v8: ics 내용 누락 {needle!r}")
            check("\r\n" in ics_txt and "\r\n " in ics_txt, "home v8: ics CRLF/줄 접기 없음")
            ics_msg = page.locator('[data-out="icsMsg"]').inner_text()
            check("genrank-c15-reminders.ics" in ics_msg and "2026-12-31" in ics_msg, f"home v8: icsMsg={ics_msg!r}")
            check(len(ics_raw) > 900, f"home v8: ics 파일이 너무 작음 ({len(ics_raw)}B)")
            # 데이터 출처 분리 캡션 (홈 + /bias/)
            api_map_txt = page.locator('#loss-receipt [data-api-map]').inner_text()
            for needle in ("데이터 출처 분리", "data/genrank_snapshot.json", "data/terms_official.json",
                           "rankings.rankings[].rank", "citations.domains[].domain", "week_start 2026-12-20",
                           "previous_week 2026-12-13", "scripts/calc.py", "verified_on 2026-12-22",
                           "순위·점수·질문·인용·측정 주는 GenRank API v2 응답"):
                check(needle in api_map_txt, f"home v8: api-map 문구 누락 {needle!r}")
            page.goto(base + "/bias/", wait_until="networkidle")
            check(page.locator('#ai-audit [data-api-map]').count() == 1, "bias v8: 데이터 출처 분리 캡션 없음")
            page.evaluate("localStorage.clear()")
            page.goto(base + "/", wait_until="networkidle")

            # ── v9 — AI 오추천 10초 진단소: 3문항 진단 게임 → 직감 적중 배지 → 순수 GenRank API v2 실측 영수증 ──
            api_rep = ssg.api_only_report(site)
            check(page.locator("#diagnosis").count() == 1, "home v9: #diagnosis 없음")
            check(page.locator('#diagnosis [data-dx-q="1"] [data-scenario]').count() == 4, "home v9: 1번 내 소비 유형 칩 4개 아님")
            check(page.locator('#diagnosis [data-dx-g1]').count() == 2 and page.locator('#diagnosis [data-dx-g2]').count() == 2,
                  "home v9: 2·3번 직감 선택 버튼 2개씩 아님")
            check(page.locator('[data-out="dxBadge"]').inner_text() == "직감 대기 중",
                  f"home v9: 초기 dxBadge={page.locator('[data-out=\"dxBadge\"]').inner_text()!r}")
            check(page.locator('[data-dx-result]').get_attribute("data-dx-hits") == "", "home v9: 초기 data-dx-hits 가 비어 있지 않음")
            v_commute_dx = ssg.wallet_view(site, ssg.MINI_SCENARIOS[0])
            check(page.locator('[data-out="dxReveal"]').inner_text() == ssg.dx_reveal_text(v_commute_dx, api_rep),
                  f"home v9: 초기 dxReveal={page.locator('[data-out=\"dxReveal\"]').inner_text()!r}")
            dx_box = page.locator("#diagnosis").bounding_box()
            check(bool(dx_box) and dx_box["y"] < 400, f"home v9: #diagnosis 첫 화면 위치 아님 {dx_box}")
            bar_top_dx = page.locator('#loss-receipt .receipt [data-action-bar="home"]').evaluate(
                "e => Math.round(e.getBoundingClientRect().top + window.scrollY)")
            check(bar_top_dx < 900, f"home v9: 진단 게임 추가 후 지금 할 일 3단계 바가 첫 화면 밖 (top={bar_top_dx}px)")
            # 정답 찍기: 다를 것 같다 + 네이버 블로그·카페 → 직감 적중 2/2
            page.click('[data-dx-g1="diff"]')
            page.click('[data-dx-g2="naver"]')
            page.wait_for_timeout(150)
            check(page.locator('[data-out="dxBadge"]').inner_text() == "직감 적중 2/2",
                  f"home v9: 2/2 배지={page.locator('[data-out=\"dxBadge\"]').inner_text()!r}")
            check(page.locator('[data-dx-result]').get_attribute("data-dx-hits") == "2", "home v9: data-dx-hits != 2")
            check("AI 오추천을 정확히" in page.locator('[data-out="dxDesc"]').inner_text(), "home v9: 2/2 설명 없음")
            check(page.locator('[data-dx-g1="diff"]').get_attribute("aria-pressed") == "true"
                  and page.locator('[data-dx-g1="same"]').get_attribute("aria-pressed") == "false", "home v9: g1 aria-pressed 불일치")
            check("g1=diff" in page.url and "g2=naver" in page.url, f"home v9: 진단 URL 쿼리 저장 안 됨 {page.url}")
            check("dx-opt--hit" in (page.locator('[data-dx-g1="diff"]').get_attribute("class") or ""), "home v9: 정답 버튼 강조 없음")
            # 오답 찍기: 같을 것 같다 → 직감 적중 1/2 (g2=naver 유지)
            page.click('[data-dx-g1="same"]')
            page.wait_for_timeout(150)
            check(page.locator('[data-out="dxBadge"]').inner_text() == "직감 적중 1/2",
                  f"home v9: 1/2 배지={page.locator('[data-out=\"dxBadge\"]').inner_text()!r}")
            check(page.locator('[data-dx-result]').get_attribute("data-dx-hits") == "1", "home v9: data-dx-hits != 1")
            check("dx-opt--miss" in (page.locator('[data-dx-g1="same"]').get_attribute("class") or ""), "home v9: 오답 버튼 표시 없음")
            # 둘 다 오답 → AI에 속을 뻔했어요 (0/2)
            page.click('[data-dx-g2="official"]')
            page.wait_for_timeout(150)
            dx0 = page.locator('[data-out="dxBadge"]').inner_text()
            dx0_desc = page.locator('[data-out="dxDesc"]').inner_text()
            check(dx0 == "직감 적중 0/2" and "AI에 속을 뻔했어요 (0/2)" in dx0_desc, f"home v9: 0/2 배지={dx0!r} / {dx0_desc!r}")
            check(page.locator('[data-dx-result]').get_attribute("data-dx-hits") == "0", "home v9: data-dx-hits != 0")
            # URL 쿼리 복원: ?scenario=travel&g1=diff&g2=naver → 2/2 배지 + 선택 상태 복원
            page.goto(base + "/?scenario=travel&g1=diff&g2=naver", wait_until="networkidle")
            check(page.locator('[data-out="dxBadge"]').inner_text() == "직감 적중 2/2",
                  f"home v9: URL 복원 후 배지={page.locator('[data-out=\"dxBadge\"]').inner_text()!r}")
            check(page.locator('[data-dx-g1="diff"]').get_attribute("aria-pressed") == "true"
                  and page.locator('[data-dx-g2="naver"]').get_attribute("aria-pressed") == "true",
                  "home v9: URL 복원 후 버튼 선택 상태 복원 안 됨")
            check("scenario=travel" in page.url and "g1=diff" in page.url and "g2=naver" in page.url, f"home v9: 복원 URL={page.url}")
            v_travel_dx = ssg.wallet_view(site, next(x for x in ssg.MINI_SCENARIOS if x["id"] == "travel"))
            check(page.locator('[data-out="dxReveal"]').inner_text() == ssg.dx_reveal_text(v_travel_dx, api_rep),
                  "home v9: travel dxReveal 불일치")
            # 시나리오 변경 → 실측 정답 문장 즉시 갱신
            page.click('[data-scenario="commute"]')
            page.wait_for_timeout(150)
            check(page.locator('[data-out="dxReveal"]').inner_text() == ssg.dx_reveal_text(v_commute_dx, api_rep),
                  "home v9: 칩 변경 후 dxReveal 미갱신")
            # 내 진단 결과 링크 복사 → g1/g2 포함 주소
            page.click('[data-act="copy-link"]')
            page.wait_for_timeout(250)
            clip_dx = page.evaluate("navigator.clipboard.readText()")
            check(clip_dx == base + "/?scenario=commute&curCard=shinhan-mr-life&curBank=kakao-bank&g1=diff&g2=naver",
                  f"home v9: 진단 링크 clipboard={clip_dx!r}")
            check("g1=diff" in page.locator('[data-out="copyMsg"]').inner_text(), "home v9: copyMsg 에 g1 없음")
            # 순수 GenRank API v2 실측 영수증 (data-api-only) · 이번 주 불안정 TOP 3
            api_box = page.locator('#loss-receipt [data-api-only]')
            check(api_box.count() == 1, "home v9: [data-api-only] 영수증 없음")
            check(page.locator('#loss-receipt .receipt [data-api-only]').count() == 1, "home v9: data-api-only 가 .receipt 안에 없음")
            rel_pos = page.evaluate("""() => {
                const rec = document.querySelector('#loss-receipt .receipt');
                const api = document.querySelector('[data-api-only]');
                const audit = document.querySelector('[data-ai-audit]');
                return {recAfterApi: !!(api.compareDocumentPosition(rec) & Node.DOCUMENT_POSITION_PRECEDING),
                        apiBeforeAudit: !!(api.compareDocumentPosition(audit) & Node.DOCUMENT_POSITION_FOLLOWING)};
            }""")
            check(rel_pos["recAfterApi"] and rel_pos["apiBeforeAudit"], f"home v9: data-api-only 위치 오류 {rel_pos}")
            api_txt = api_box.inner_text()
            for needle in ("순수 GenRank API v2 실측 영수증", "공식 약관 미사용", "data/genrank_snapshot.json",
                           "이번 주 AI 추천 불안정 TOP 3", "KB국민 트래블러스 체크", "▲11계단", "신한카드 Air One", "▲7계단",
                           "KB국민 굿데이카드", "▼7계단", "신용카드 179개 · 은행 89개", "신용카드 13/20개", "은행 12/20개",
                           "21.41점", "5.28점", "2.0배", "2.1배", "blog.naver.com", "활성 질문 15개 중", "최대 격차 5계단",
                           "실측 정답 2 · 다를 것 같다"):
                check(needle in api_txt, f"home v9: API-only 영수증 문구 누락 {needle!r}")
            check(api_box.locator('[data-unstable]').count() == 3, "home v9: 불안정 TOP 3 항목 3개 아님")
            check(api_box.locator('[data-unstable="1"] a[href*="genrank.com/ko-kr/e/"]').count() >= 1,
                  "home v9: 불안정 TOP 1 GenRank.com 인라인 링크 없음")
            check(api_box.locator('a[href*="genrank.com"]').count() >= 8,
                  f"home v9: API-only GenRank 링크 {api_box.locator('a[href*=\"genrank.com\"]').count()}개 (8+ 기대)")
            page.locator("#diagnosis").screenshot(path=str(SHOT_DIR / "diagnosis-desktop.png"))
            page.evaluate("localStorage.clear()")
            page.goto(base + "/", wait_until="networkidle")

            # ── v5 — ?empty=1 빈 입력 상태 데모 (홈·카드·은행) ──
            page.goto(base + "/?empty=1", wait_until="networkidle")
            check(page.locator('[data-out="scEmpty"]').is_visible(), "home ?empty=1: 빈 입력 상태 안내가 안 보임")
            emp = ssg.wallet_view(site, ssg.EMPTY_CONDITION)
            check(page.locator('[data-out="receiptCond"]').inner_text() == ssg.receipt_cond_short(ssg.EMPTY_CONDITION),
                  f"home ?empty=1: receiptCond={page.locator('[data-out=\"receiptCond\"]').inner_text()!r}")
            check(page.locator('[data-out="receiptLoss"]').inner_text() == ssg.signed_won(emp["totalDiff"]),
                  f"home ?empty=1: receiptLoss={page.locator('[data-out=\"receiptLoss\"]').inner_text()!r} ≠ {ssg.signed_won(emp['totalDiff'])!r}")
            check("?empty=1" in page.url, f"home ?empty=1: URL 유지 안 됨 {page.url}")
            page.click('[data-act="restore-scenario"]')
            page.wait_for_timeout(150)
            check(not page.locator('[data-out="scEmpty"]').is_visible() and "scenario=commute" in page.url,
                  f"home ?empty=1: 기본 시나리오 복원 실패 ({page.url})")
            page.goto(base + "/card/?empty=1", wait_until="networkidle")
            check(page.locator('[data-out="empty"]').is_visible(), "card ?empty=1: 빈 결과 안내가 안 보임")
            check("빈 입력 상태 데모(?empty=1)" in page.locator('[data-out="restoreMsg"]').inner_text(),
                  f"card ?empty=1: restoreMsg={page.locator('[data-out=\"restoreMsg\"]').inner_text()!r}")
            check(page.input_value('[data-num="total"]') == "0", "card ?empty=1: 총액이 0원이 아님")
            page.goto(base + "/bank/?empty=1", wait_until="networkidle")
            check(page.locator('[data-out="empty"]').is_visible(), "bank ?empty=1: 빈 결과 안내가 안 보임")
            check("빈 입력 상태 데모(?empty=1)" in page.locator('[data-out="restoreMsg"]').inner_text(),
                  f"bank ?empty=1: restoreMsg={page.locator('[data-out=\"restoreMsg\"]').inner_text()!r}")
            check(page.input_value('[data-num="principal"]') == "0", "bank ?empty=1: 예치금이 0원이 아님")

            # ── v5 — ?slow=1 지연·오류 배너 데모 (3초 타임아웃 배너 → 3.6초 뒤 자동 복구) ──
            for slow_path, ready_sel in (("/?slow=1", '[data-out="receiptLoss"]'), ("/card/?slow=1", '[data-out="sumCats"]')):
                page.goto(base + slow_path, wait_until="domcontentloaded")
                page.wait_for_timeout(400)
                check(not page.locator('[data-out="loadErr"]').is_visible(), f"{slow_path}: 3초 전에 오류 배너가 벌써 보임")
                page.wait_for_timeout(2900)
                err_txt = page.locator('[data-out="loadErr"]').inner_text() if page.locator('[data-out="loadErr"]').is_visible() else ""
                check(page.locator('[data-out="loadErr"]').is_visible() and "지연" in err_txt and "?slow=1" in err_txt,
                      f"{slow_path}: 3초 지연 배너가 안 보임 ({err_txt!r})")
                page.wait_for_timeout(1100)
                check(not page.locator('[data-out="loadErr"]').is_visible(), f"{slow_path}: 지연 후 배너 자동 복구 안 됨")
                check(page.locator(ready_sel).inner_text() != "", f"{slow_path}: 지연 후 계산 결과 없음")
                check(page.evaluate("window.__c15ready === true"), f"{slow_path}: 지연 후 __c15ready 아님")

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
                  f"card gap deep-oil={page.locator('.result[data-slug="shinhan-deep-oil"] [data-gap]').inner_text()!r}")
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
            for k in ("total", "utility", "fuel", "mart", "convenience", "overseas"):
                page.fill(f'[data-num="{k}"]', "0")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="empty"]').is_visible(), "card: 빈 결과 안내가 안 보임 (0원)")
            check(not page.locator('[data-out="below"]').is_visible(), "card: 0원인데 30만원 미만 안내가 보임")
            page.click('[data-out="empty"] [data-reset]')
            page.wait_for_timeout(150)
            check(not page.locator('[data-out="empty"]').is_visible() and page.locator('[data-out="sumCats"]').inner_text() == "950,000원",
                  "card: 빈 결과 안내의 원클릭 복원 실패")
            for k in ("utility", "fuel", "mart", "convenience", "overseas"):
                page.fill(f'[data-num="{k}"]', "0")
            page.fill('[data-num="total"]', "200000")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="below"]').is_visible(), "card: 30만원 미만 안내가 안 보임")
            page.goto(base + "/card/?total=800000&utility=100000&fuel=0&mart=100000&convenience=50000&overseas=400000", wait_until="networkidle")
            check(page.locator('[data-out="restoreMsg"]').is_visible(), "card URL 복원: 안내 문구 안 보임")
            check(page.locator('[data-out="sumCats"]').inner_text() == "650,000원", f"card URL 복원 sumCats={page.locator('[data-out="sumCats"]').inner_text()!r}")
            page.goto(base + "/card/?total=abc&utility=99999999", wait_until="networkidle")
            rm = page.locator('[data-out="restoreMsg"]').inner_text()
            check("읽을 수 없는 값 2개" in rm and page.input_value('[data-num="utility"]') == "1000000",
                  f"card URL 잘못된 값 처리: msg={rm!r} utility={page.input_value('[data-num="utility"]')!r}")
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
            print_checks.append({"path": "/card/", "receipt_visible": page.locator(".print-receipt").is_visible(),
                                 "masthead_hidden": not page.locator(".masthead").is_visible(),
                                 "content_visible": page.locator(".print-receipt").is_visible()})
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
                  f"bank gap k-bank={page.locator('.result[data-slug="k-bank"] [data-gap]').inner_text()!r}")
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
            page.fill('[data-num="principal"]', "0")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="empty"]').is_visible(), "bank: 빈 결과 안내가 안 보임 (0원)")
            page.click('[data-out="empty"] [data-reset]')
            page.wait_for_timeout(150)
            check(page.input_value('[data-num="principal"]') == "10000000" and not page.locator('[data-out="empty"]').is_visible(),
                  "bank: 빈 결과 안내의 원클릭 복원 실패")
            page.fill('[data-num="principal"]', "150000000")
            page.wait_for_timeout(150)
            check(page.locator('[data-out="protect"]').is_visible(), "bank: 예금자보호 경고가 안 보임 (1.5억)")
            page.goto(base + "/bank/?principal=2000000&months=12&prefer=0", wait_until="networkidle")
            check(page.locator('[data-out="restoreMsg"]').is_visible(), "bank URL 복원: 안내 문구 안 보임")
            check(page.locator('.result[data-slug="kb-kookmin"] [data-field="net"]').inner_text() == "1,692원",
                  "bank URL 복원: 우대 해제 조건 반영 안 됨")
            check(not page.locator("#chk-prefer").is_checked(), "bank URL 복원: 우대 체크박스 복원 안 됨")
            page.goto(base + "/bank/", wait_until="networkidle")
            off_href = page.locator('[data-out="officialLink"]').get_attribute("href")
            check(off_href == next(b for b in site.banks if b["slug"] == "k-bank")["official_url"], f"bank officialLink={off_href!r}")
            page.emulate_media(media="print")
            pr_txt = page.locator(".print-receipt").inner_text()
            check(page.locator(".print-receipt").is_visible() and "케이뱅크" in pr_txt and "153,126원" in pr_txt,
                  "bank print: 비교 영수증 내용 누락")
            print_checks.append({"path": "/bank/", "receipt_visible": page.locator(".print-receipt").is_visible(),
                                 "masthead_hidden": not page.locator(".masthead").is_visible(),
                                 "content_visible": page.locator(".print-receipt").is_visible()})
            page.emulate_media(media="screen")
            page.evaluate("localStorage.clear()")

            # ── /bias/ — AI 인용 편향 역추적 리포트: 내보내기 버튼 5종 실제 다운로드 검증 ──
            page.goto(base + "/bias/", wait_until="networkidle")
            btns = page.locator("[data-export]").count()
            check(btns == 5, f"bias: 내보내기 버튼 {btns}개 (5 기대)")
            check(page.locator("#ai-audit .audit-table--products tbody tr").count() == 12,
                  "bias v6: 12개 상품 갭 표 행 수가 12가 아님")
            audit_bias_txt = page.locator("#ai-audit").inner_text()
            for needle in ("AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4", "AI 맹점 지수 1.17계단",
                           "과대평가 TOP 1", "숨은 1위 TOP 1", "토스뱅크 통장", "케이뱅크 플러스박스"):
                check(needle in audit_bias_txt, f"bias v6: #ai-audit 문구 누락 {needle!r}")
            expected_files = {
                "json": "genrank-c15-bias-report-2026-12-20.json",
                "csv-domains": "genrank-c15-citation-domains-2026-12-20.csv",
                "csv-questions": "genrank-c15-questions-2026-12-20.csv",
                "csv-weekly": "genrank-c15-weekly-change-2026-12-20.csv",
                "csv-audit": "genrank-c15-ai-audit-2026-12-20.csv",
            }
            for key, fname in expected_files.items():
                with page.expect_download() as dl_info:
                    page.click(f'[data-export="{key}"]')
                dl = dl_info.value
                check(dl.suggested_filename == fname, f"bias export {key}: 파일명 {dl.suggested_filename!r} ≠ {fname!r}")
                dl_path = dl.path()
                raw = Path(dl_path).read_bytes() if dl_path else b""
                text = raw.decode("utf-8-sig")
                if key == "json":
                    parsed = json.loads(text)
                    check(len(parsed.get("domains", [])) == 40, "bias export json: domains 40 아님")
                    check(len(parsed.get("questions", [])) == 19, "bias export json: questions 19 아님")
                    aud_j = parsed.get("ai_audit", {})
                    check(aud_j.get("hits") == {"card": 2, "bank": 0, "wallet": 0}, f"bias export json: ai_audit hits {aud_j.get('hits')!r}")
                    check(len(aud_j.get("products", [])) == 12, "bias export json: ai_audit products 12 아님")
                else:
                    check(raw.startswith(b"\xef\xbb\xbf"), f"bias export {key}: UTF-8 BOM 없음")
                    lines = [ln for ln in text.split("\n") if ln.strip()]
                    expect_lines = {"csv-domains": 41, "csv-questions": 20, "csv-weekly": 17, "csv-audit": 13}[key]
                    check(len(lines) == expect_lines, f"bias export {key}: {len(lines)}행 (헤더+{expect_lines - 1} 기대)")
                page.wait_for_timeout(150)
                status = page.locator('[data-out="exportMsg"]').inner_text()
                check("저장됨" in status and fname in status, f"bias export {key}: 상태 문구 {status!r}")
                export_checks.append({"key": key, "filename": fname, "bytes": len(raw)})
            page.screenshot(path=str(SHOT_DIR / "bias-desktop.png"), full_page=True)

            # 인쇄 모드: 영수증 페이지는 영수증만, 그 외(리포트·브랜드)는 머리글·바닥글만 숨기고 본문 유지
            page.emulate_media(media="print")
            check(not page.locator(".masthead").is_visible(), "bias print: 머리글이 안 숨겨짐")
            check(page.locator("main h1").is_visible(), "bias print: 인쇄 모드에서 본문이 사라짐")
            print_checks.append({"path": "/bias/", "receipt_visible": False,
                                 "masthead_hidden": not page.locator(".masthead").is_visible(),
                                 "content_visible": page.locator("main h1").is_visible()})
            page.emulate_media(media="screen")
            page.goto(base + "/brands/shinhan-mr-life/", wait_until="networkidle")
            page.emulate_media(media="print")
            check(not page.locator(".masthead").is_visible(), "brand print: 머리글이 안 숨겨짐")
            check(page.locator("main h1").is_visible(), "brand print: 인쇄 모드에서 본문이 사라짐")
            print_checks.append({"path": "/brands/shinhan-mr-life/", "receipt_visible": False,
                                 "masthead_hidden": not page.locator(".masthead").is_visible(),
                                 "content_visible": page.locator("main h1").is_visible()})
            page.emulate_media(media="screen")
            ctx.close()

            # ── 모바일 390: 16페이지 전수 감사 + 터치 타깃 ──
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mpage = mctx.new_page()
            mpage.on("console", lambda msg: console_errors.append(f"mobile console.{msg.type}: {msg.text}") if msg.type == "error" else None)
            mpage.on("pageerror", lambda exc: console_errors.append(f"mobile pageerror: {exc}"))
            min_touch_overall: int | None = None
            for name, path in all_pages:
                before = len(console_errors)
                mpage.goto(base + path, wait_until="networkidle")
                overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if overflow > 1:
                    failures.append(f"mobile {path}: 가로 넘침 {overflow}px")
                title = mpage.title()
                h1 = mpage.locator("h1").count()
                if h1 != 1:
                    failures.append(f"mobile {path}: h1 개수 {h1}")
                min_h, small = touch_min(mpage)
                if small:
                    failures.append(f"mobile {path}: 터치 영역 44px 미만 {small}")
                if min_h is not None and (min_touch_overall is None or min_h < min_touch_overall):
                    min_touch_overall = min_h
                audit_rows.append({
                    "path": path, "title": title, "viewport": "mobile", "width": 390,
                    "h1": h1, "overflow_px": overflow, "console_errors": len(console_errors) - before,
                    "min_touch_px": min_h, "og_image": mpage.locator('meta[property="og:image"]').get_attribute("content") or "",
                })
                if path in mobile_shots:
                    mpage.screenshot(path=str(SHOT_DIR / mobile_shots[path]), full_page=True)
                if path == "/":
                    mpage.locator("#loss-receipt .receipt").screenshot(path=str(SHOT_DIR / "receipt-mobile.png"))
                    mpage.locator("#switch").screenshot(path=str(SHOT_DIR / "switch-mobile.png"))
                if path in preview_names:
                    mpage.screenshot(path=str(OUT_DIR / f"preview_{preview_names[path]}_mobile.png"), full_page=True)
                print(f"  감사(390):  {path:<40} overflow={overflow}px  min_touch={min_h}px")
            # 모바일 미니 검산기 동작 확인
            mpage.goto(base + "/", wait_until="networkidle")
            mpage.click('[data-scenario="parking"]')
            mpage.wait_for_timeout(150)
            check("560,126원" in mpage.locator('[data-out="scBestTotalNet"]').inner_text(),
                  f"mobile home chip: {mpage.locator('[data-out="scBestTotalNet"]').inner_text()!r}")
            overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 1:
                failures.append(f"mobile home(after chip): 가로 넘침 {overflow}px")
            # v9: 모바일에서도 10초 진단 게임 동작 + 넘침 0
            mpage.goto(base + "/", wait_until="networkidle")
            mpage.click('[data-dx-g1="diff"]')
            mpage.click('[data-dx-g2="naver"]')
            mpage.wait_for_timeout(150)
            check(mpage.locator('[data-out="dxBadge"]').inner_text() == "직감 적중 2/2",
                  f"mobile home v9: 배지={mpage.locator('[data-out=\"dxBadge\"]').inner_text()!r}")
            check("g1=diff" in mpage.url and "g2=naver" in mpage.url, f"mobile home v9: URL {mpage.url}")
            overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 1:
                failures.append(f"mobile home v9(after diagnosis): 가로 넘침 {overflow}px")
            mpage.evaluate("localStorage.clear()")
            mpage.goto(base + "/", wait_until="networkidle")
            # v8: 모바일에서도 저장·비교 박스와 .ics 버튼이 넘침 없이 동작
            mpage.evaluate("localStorage.clear()")
            mpage.reload(wait_until="networkidle")
            mpage.click('[data-act="save-cond"]')
            mpage.wait_for_timeout(150)
            mpage.click('[data-scenario="firstcard"]')
            mpage.wait_for_timeout(150)
            check(mpage.locator('[data-out="condSaveBox"]').is_visible()
                  and "저장 조건 대비 " in mpage.locator('[data-out="condCompare"]').inner_text(),
                  "mobile home v8: 저장 조건 비교가 보이지 않음")
            check(mpage.locator('[data-act="download-ics"]').is_visible(), "mobile home v8: .ics 버튼 안 보임")
            overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 1:
                failures.append(f"mobile home(after cond save): 가로 넘침 {overflow}px")
            mpage.evaluate("localStorage.clear()")
            mctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if console_errors:
        failures.extend(console_errors)

    # ── 실측 감사 결과 저장 (docs/design-notes.md 의 근거) ──
    if audit_rows:
        d_rows = [r for r in audit_rows if r["viewport"] == "desktop"]
        m_rows = [r for r in audit_rows if r["viewport"] == "mobile"]
        audit = {
            "measured_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "browser": f"Playwright Chromium headless {browser_version}",
            "pages_audited": len(all_pages),
            "viewports": {"desktop": 1280, "mobile": 390},
            "rows": audit_rows,
            "summary": {
                "desktop_runs": len(d_rows),
                "mobile_runs": len(m_rows),
                "desktop_overflow_max_px": max(r["overflow_px"] for r in d_rows),
                "mobile_overflow_max_px": max(r["overflow_px"] for r in m_rows),
                "console_errors_total": sum(r["console_errors"] for r in audit_rows),
                "mobile_min_touch_px": min((r["min_touch_px"] for r in m_rows if r["min_touch_px"] is not None), default=None),
                "h1_all_one": all(r["h1"] == 1 for r in audit_rows),
            },
            "print_checks": print_checks,
            "export_checks": export_checks,
        }
        AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  감사 결과 저장: docs/design-audit.json  ·  {audit['summary']}")

    if failures:
        print("FAILURES:")
        for f in failures:
            print("  -", f)
        return 1
    print("PREVIEW CAPTURE + BROWSER CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
