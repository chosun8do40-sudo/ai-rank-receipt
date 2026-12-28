#!/usr/bin/env python3
"""빌드 산출물(dist) 정적 검증 — SEO 메타, 내부 링크, 필수 문구, 금지 요소, 비밀키 미노출.

실행: python3 genrank_c15/app/tests/site_check.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import struct
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from lxml import html as LH

APP_DIR = Path(__file__).resolve().parent.parent
DIST = APP_DIR / "dist"
sys.path.insert(0, str(APP_DIR))
import build as ssg  # noqa: E402

BANNED_WORDS = ["한눈에", "AI 기반", "인사이트", "스마트한", "글래스"]
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2190-\u21FF\u2700-\u27BF]"
    # ↑ 화살표(→)는 텍스트 기호로 허용하므로 제외: →(2192)만 허용 목록 처리
)


def is_emoji(ch: str) -> bool:
    cp = ord(ch)
    if cp in (0x2192, 0x2190):  # → ← 는 텍스트 화살표로 허용
        return False
    return (
        0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or cp == 0xFE0F
        or 0x1F1E6 <= cp <= 0x1F1FF
    )


def main() -> int:
    site = ssg.Site()
    failures: list[str] = []
    base_path = getattr(ssg, "BASE_PATH", "")
    html_files = sorted(DIST.rglob("*.html"))
    print(f"HTML 파일 {len(html_files)}개 검사 · SITE_URL={ssg.SITE_URL} · BASE_PATH={base_path or '/'}")

    def resolve_internal(rel: str, raw_url: str, kind: str) -> Path | None:
        """사이트 내부 URL을 dist 안의 파일 경로로 해석한다. 서브경로 배포도 지원."""
        target = unquote(urlsplit(raw_url).path)
        if target.startswith("/"):
            if base_path:
                if target == base_path:
                    target = "/"
                elif target.startswith(base_path + "/"):
                    target = target[len(base_path):]
                else:
                    failures.append(f"{rel}: {kind} '{raw_url}' 가 배포 서브경로({base_path}) 밖을 가리킴")
                    return None
            resolved = (DIST / target.lstrip("/")).resolve()
        else:
            resolved = (f.parent / target).resolve()
        if target.endswith("/") or target == "":
            resolved = resolved / "index.html"
        if not str(resolved).startswith(str(DIST.resolve())):
            failures.append(f"{rel}: {kind}가 dist 밖으로 나감: {raw_url}")
            return None
        if not resolved.exists():
            failures.append(f"{rel}: 깨진 {kind}: {raw_url} → {resolved.relative_to(DIST.resolve()) if str(resolved).startswith(str(DIST.resolve())) else resolved}")
            return None
        return resolved

    titles: dict[str, str] = {}
    descs: dict[str, str] = {}
    canonicals: set[str] = set()
    og_images: dict[str, str] = {}
    og_png_info: dict[str, tuple[int, int, int]] = {}

    for f in html_files:
        rel = f.relative_to(DIST).as_posix()
        is_404 = rel == "404.html"
        raw = f.read_text(encoding="utf-8")
        tree = LH.fromstring(raw)
        path_for_url = "/" + rel if rel != "index.html" else "/"
        # 1) head
        title_el = tree.find(".//head/title")
        title = (title_el.text or "").strip() if title_el is not None else ""
        if not title:
            failures.append(f"{rel}: <title> 없음")
        if title in titles:
            failures.append(f"{rel}: <title> 중복 — {title} (also {titles[title]})")
        titles[title] = rel

        desc_el = tree.xpath('.//head/meta[@name="description"]/@content')
        desc = desc_el[0].strip() if desc_el else ""
        if not desc:
            failures.append(f"{rel}: meta description 없음")
        elif not is_404 and not (60 <= len(desc) <= 220):
            failures.append(f"{rel}: meta description 길이 {len(desc)} (60~220 권장)")
        if desc in descs:
            failures.append(f"{rel}: meta description 중복 (also {descs[desc]})")
        descs[desc] = rel

        for prop in ("og:title", "og:description", "og:image", "og:url", "og:type", "og:site_name"):
            if not tree.xpath(f'.//head/meta[@property="{prop}"]/@content'):
                failures.append(f"{rel}: {prop} 없음")
        if not tree.xpath('.//head/meta[@name="twitter:card"]/@content'):
            failures.append(f"{rel}: twitter:card 없음")
        og_image = tree.xpath('.//head/meta[@property="og:image"]/@content')
        tw_image = tree.xpath('.//head/meta[@name="twitter:image"]/@content')
        can = tree.xpath('.//head/link[@rel="canonical"]/@href')
        if not can:
            failures.append(f"{rel}: canonical 없음")
        else:
            if not is_404:
                canonicals.add(can[0])
            if not can[0].startswith(ssg.SITE_URL):
                failures.append(f"{rel}: canonical 이 SITE_URL 밖: {can[0]}")
        if is_404:
            if not og_image or not og_image[0].endswith("/og-image.png"):
                failures.append(f"{rel}: 404 og:image 가 기본 og-image.png 가 아님: {og_image}")
        elif can:
            page_path = can[0][len(ssg.SITE_URL):] if can[0].startswith(ssg.SITE_URL) else path_for_url
            expected_rel = ssg.og_image_rel_path(page_path)
            expected_og = ssg.SITE_URL + "/" + expected_rel
            if not og_image:
                failures.append(f"{rel}: og:image 없음")
            elif og_image[0] != expected_og:
                failures.append(f"{rel}: og:image 불일치 {og_image[0]} != {expected_og}")
            if not tw_image or tw_image[0] != (og_image[0] if og_image else ""):
                failures.append(f"{rel}: twitter:image 가 og:image 와 다름")
            og_images[page_path] = og_image[0] if og_image else ""
            og_file = DIST / expected_rel
            if not og_file.exists():
                failures.append(f"{rel}: og:image 파일 없음 {expected_rel}")
            else:
                png_head = og_file.read_bytes()[:24]
                if png_head[:8] != b"\x89PNG\r\n\x1a\n":
                    failures.append(f"{rel}: og:image 가 PNG 가 아님 {expected_rel}")
                else:
                    w, h = struct.unpack(">II", png_head[16:24])
                    og_png_info[page_path] = (w, h, og_file.stat().st_size)
                    if (w, h) != (1200, 630):
                        failures.append(f"{rel}: og:image 크기 {w}×{h} (1200×630 기대) {expected_rel}")
                    if og_file.stat().st_size < 3000:
                        failures.append(f"{rel}: og:image 파일이 너무 작음 {expected_rel} ({og_file.stat().st_size}B)")
            # JSON-LD 객체에 페이지별 image 가 들어갔는지
            ld_imgs = []
            for ld_el in tree.xpath('.//script[@type="application/ld+json"]'):
                try:
                    obj = json.loads(ld_el.text or "")
                except Exception:  # noqa: BLE001
                    continue
                if isinstance(obj, dict) and obj.get("image"):
                    ld_imgs.append(obj["image"])
            if ld_imgs and expected_og not in ld_imgs:
                failures.append(f"{rel}: JSON-LD image 가 페이지별 og:image({expected_og}) 와 다름: {ld_imgs[:2]}")
            if not ld_imgs:
                failures.append(f"{rel}: JSON-LD image 없음")
        if tree.xpath('.//meta[@name="robots" and contains(@content, "noindex")]'):
            failures.append(f"{rel}: noindex 금지")
        if tree.get("lang") != "ko":
            failures.append(f"{rel}: html lang!=ko ({tree.get('lang')!r})")

        h1s = tree.xpath(".//h1")
        if len(h1s) != 1:
            failures.append(f"{rel}: h1 개수 {len(h1s)}")
        if not is_404:
            for ld in tree.xpath('.//script[@type="application/ld+json"]'):
                try:
                    json.loads(ld.text or "")
                except Exception as exc:  # noqa: BLE001
                    failures.append(f"{rel}: JSON-LD 파싱 실패 {exc}")

        # 2) 내부 링크 — <a href> 뿐 아니라 리소스(href/src)의 루트 기준 경로도 서브경로 안이어야 한다
        for href in tree.xpath(".//a/@href"):
            if href.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            if href.startswith("#"):
                continue
            if href.startswith("javascript:"):
                failures.append(f"{rel}: javascript: 링크")
                continue
            resolve_internal(rel, href, "내부 링크")
        for raw_url in tree.xpath(".//@href | .//@src"):
            if raw_url.startswith(("#", "data:", "javascript:", "mailto:", "tel:")):
                continue
            if raw_url.startswith(("http://", "https://")):
                continue
            if raw_url.startswith("/"):
                resolve_internal(rel, raw_url, "리소스 경로")
            elif raw_url.startswith("//"):
                failures.append(f"{rel}: 프로토콜 상대 경로 '{raw_url}' 사용")

        # 3-2) 전 페이지 공통: 1급 내비게이션에 근거 데이터(/bias/) 링크 + 페이지별 출처 바
        if not re.search(r'href="[^"]*bias/"', raw):
            failures.append(f"{rel}: 내비게이션에 /bias/ 링크 없음")
        if "근거 데이터" not in raw:
            failures.append(f"{rel}: '근거 데이터' 문구 없음")
        if not is_404 and "github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/route-map.md" not in raw:
            failures.append(f"{rel}: docs/route-map.md 링크 없음 (푸터)")
        if not is_404:
            if 'data-page-source' not in raw:
                failures.append(f"{rel}: 페이지 출처 바(data-page-source) 없음")
            page_canon = can[0] if can else ""
            if not page_canon or page_canon not in raw:
                failures.append(f"{rel}: 페이지 출처 바에 라이브 URL/canonical 없음 ({page_canon})")
            page_og = og_image[0] if og_image else ""
            if not page_og or page_og not in raw:
                failures.append(f"{rel}: 페이지 출처 바에 og:image 1200×630 경로 없음 ({page_og})")
            if "canonical" not in raw or "1200×630" not in raw or "HTTP 200" not in raw:
                failures.append(f"{rel}: 페이지 출처 바 문구(canonical/1200×630/HTTP 200) 누락")

        # 3) 금지어·이모지
        text = tree.text_content()
        for w in BANNED_WORDS:
            if w in raw:
                failures.append(f"{rel}: 금지 문구 '{w}' 포함")
        emojis = sorted(set(ch for ch in text if is_emoji(ch)))
        if emojis:
            failures.append(f"{rel}: 이모지 의심 문자 {emojis[:8]}")

        # 4) 출처·측정 주 (SVG 파비콘·404 제외)
        if rel not in ("404.html",):
            if "GenRank.com" not in raw:
                failures.append(f"{rel}: 'GenRank.com' 출처 표기 없음")
            if site.week not in raw:
                failures.append(f"{rel}: 측정 주 {site.week} 없음")

        # 5) API 키/인증 헤더 문자열 미노출
        for needle in ("GENRANK_API_KEY", "Authorization", "Bearer ", "api_key", "apiKey"):
            if needle in raw:
                failures.append(f"{rel}: 비밀키 관련 문자열 '{needle}' 노출")

    # 6) robots.txt / sitemap.xml
    robots = (DIST / "robots.txt").read_text(encoding="utf-8")
    if "Allow: /" not in robots or "Sitemap:" not in robots:
        failures.append("robots.txt: Allow / 또는 Sitemap 누락")
    if "Disallow: /" in robots:
        failures.append("robots.txt: Disallow: / 존재")
    sitemap = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    locs = set(re.findall(r"<loc>([^<]+)</loc>", sitemap))
    if canonicals != locs:
        failures.append(f"sitemap({len(locs)}) ≠ canonical({len(canonicals)}): {sorted(locs ^ canonicals)[:6]}")
    if len(locs) != 37:
        failures.append(f"sitemap URL 개수 {len(locs)} (37 기대)")
    if (ssg.SITE_URL + "/bias/") not in locs:
        failures.append("sitemap.xml: /bias/ URL 누락")
    expected_pages = ssg.all_page_paths(site)
    if len(og_images) != 37:
        failures.append(f"페이지별 og:image 가 {len(og_images)}개 (37 기대)")
    if len(set(og_images.values())) != 37:
        failures.append(f"og:image URL 이 페이지별로 고유하지 않음: {len(set(og_images.values()))}개")
    if len(og_png_info) != 37:
        failures.append(f"1200×630 og:image PNG 파일이 {len(og_png_info)}개 (37 기대)")
    for p in expected_pages:
        if p not in og_images:
            failures.append(f"og:image 매핑 누락 페이지 {p}")
        if p not in og_png_info:
            failures.append(f"og:image PNG 누락 페이지 {p}")
    if base_path:
        if not (ssg.SITE_URL.endswith(base_path)):
            failures.append(f"SITE_URL 이 BASE_PATH({base_path}) 로 끝나지 않음: {ssg.SITE_URL}")
        if any(base_path not in loc for loc in locs):
            failures.append("sitemap URL 중 BASE_PATH 미포함 항목 존재")
        if f"Sitemap: {ssg.SITE_URL}/sitemap.xml" not in robots:
            failures.append("robots.txt: Sitemap URL 이 SITE_URL 과 불일치")
        # 404.html 은 어느 하위 경로의 없는 페이지에서도 서빙되므로 루트 기준 링크가 서브경로여야 한다
        not_found_tree = LH.fromstring((DIST / "404.html").read_text(encoding="utf-8"))
        for href in not_found_tree.xpath(".//a/@href"):
            if href.startswith("/") and not (href == base_path or href.startswith(base_path + "/")):
                failures.append(f"404.html: 링크 '{href}' 가 서브경로({base_path}) 밖")
    if not (DIST / "og-image.png").exists():
        failures.append("og-image.png 없음")
    if not (DIST / ".nojekyll").exists():
        failures.append(".nojekyll 없음")

    # 7) CSS: 그라데이션·글래스모피즘 금지
    css = (DIST / "assets" / "style.css").read_text(encoding="utf-8")
    if "gradient(" in css:
        failures.append("style.css: gradient() 사용")
    if "backdrop-filter" in css:
        failures.append("style.css: backdrop-filter 사용")
    for var in ("#FAF9F6", "#1C1917", "#134E4A", "#9F1239", "#faf9f6", "#1c1917", "#134e4a", "#9f1239"):
        if var not in css and var.lower() not in css.lower():
            failures.append(f"style.css: 팔레트 {var} 미사용")

    # 8) 계산기 페이지 필수 입력/출력 요소
    card_html = (DIST / "card" / "index.html").read_text(encoding="utf-8")
    for key in ("total", "utility", "fuel", "mart", "convenience", "overseas"):
        if f'data-num="{key}"' not in card_html or f'data-range="{key}"' not in card_html:
            failures.append(f"card/index.html: 입력 {key} 누락")
    if card_html.count('class="result') < 6:
        failures.append("card/index.html: 결과 6개 미만")
    for slug in [c["slug"] for c in site.cards]:
        if f'data-slug="{slug}"' not in card_html:
            failures.append(f"card/index.html: 결과 slug {slug} 없음")
        if f'brands/{slug}/' not in card_html:
            failures.append(f"card/index.html: 브랜드 링크 {slug} 없음")
    bank_html = (DIST / "bank" / "index.html").read_text(encoding="utf-8")
    for key in ("principal", "months"):
        if f'data-num="{key}"' not in bank_html:
            failures.append(f"bank/index.html: 입력 {key} 누락")
    if 'id="chk-prefer"' not in bank_html:
        failures.append("bank/index.html: 우대조건 토글 누락")
    if bank_html.count('class="result') < 6:
        failures.append("bank/index.html: 결과 6개 미만")
    for slug in [b["slug"] for b in site.banks]:
        if f'data-slug="{slug}"' not in bank_html:
            failures.append(f"bank/index.html: 결과 slug {slug} 없음")

    # 9) 공식 출처 링크·개별 GenRank 링크가 카드/은행 페이지에 모두 존재
    for it in site.cards:
        if ssg.e(it["official_url"]) not in card_html:
            failures.append(f"card/index.html: 공식 링크 누락 {it['slug']}")
        if ssg.e(it["genrank_url"]) not in card_html:
            failures.append(f"card/index.html: GenRank 원본 링크 누락 {it['slug']}")
        if ssg.e(it["category_url"]) not in card_html:
            failures.append(f"card/index.html: GenRank 카테고리 링크 누락 {it['slug']}")
    for it in site.banks:
        if ssg.e(it["official_url"]) not in bank_html:
            failures.append(f"bank/index.html: 공식 링크 누락 {it['slug']}")
        if ssg.e(it["genrank_url"]) not in bank_html:
            failures.append(f"bank/index.html: GenRank 원본 링크 누락 {it['slug']}")
        if ssg.e(it["category_url"]) not in bank_html:
            failures.append(f"bank/index.html: GenRank 카테고리 링크 누락 {it['slug']}")

    # 10) 브랜드 페이지 12개 라우트 + 질문별 GenRank 링크 + 하단 출처 바(라이브 URL·canonical·og:image)
    for it in site.cards + site.banks:
        if not (DIST / "brands" / it["slug"] / "index.html").exists():
            failures.append(f"brands/{it['slug']}/index.html 없음")
        else:
            bh = (DIST / "brands" / it["slug"] / "index.html").read_text(encoding="utf-8")
            if "genrank.com/ko-kr/q/" not in bh:
                failures.append(f"brands/{it['slug']}/index.html: GenRank 질문 링크 없음")
            if "genrank.com/ko-kr/e/" not in bh:
                failures.append(f"brands/{it['slug']}/index.html: GenRank 브랜드 링크 없음")
            if 'data-brand-source' not in bh:
                failures.append(f"brands/{it['slug']}/index.html: 본문 하단 출처 바 없음")
            live = ssg.SITE_URL + f"/brands/{it['slug']}/"
            og = ssg.SITE_URL + "/" + ssg.og_image_rel_path(f"/brands/{it['slug']}/")
            if live not in bh or og not in bh:
                failures.append(f"brands/{it['slug']}/index.html: 라이브 URL 또는 og:image 경로 누락")

    # 11) 홈 — 이번 주 변동 배너·AI 오추천 손실액 영수증·12개월 곡선·미니 검산기·실행 액션·질문 링크
    home_html = (DIST / "index.html").read_text(encoding="utf-8")
    for needle in ('data-minicalc', 'data-scenario="commute"', 'data-scenario="travel"', 'data-scenario="parking"',
                   'data-scenario="firstcard"', 'data-out="scVerdict"', 'data-out="scBestTotalNet"',
                   'data-out="scTotalDiff"', 'data-out="scReason"', 'data-action-bar="home"',
                   'class="trace-grid"', 'AI 인용 편향 역추적', '종료 예정 프로모션', '매주 월요일',
                   'id="citation-trace"', 'id="questions"', 'data-ck-group="shinhan-deep-oil"',
                   'data-print-receipt', 'data-out="loadErr"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="loadErrMsg"', 'window.__c15fail',
                   'class="week-banner"', '이번 주 변동', '20.7점 스윙', 'D-3',
                   'AI 오추천 손실액 영수증', 'data-receipt', 'AI 오추천 손실액', 'data-out="receiptLoss"',
                   '12개월 누적 순이익 곡선', '<svg', 'polyline', 'curve-table', '흑자 전환',
                   '1개월째부터 흑자 전환', '+185,846원', '560,126원', '374,280원',
                   'data-cur-card', 'data-cur-bank', 'data-out="swVerdict"', 'data-out="swBreak"',
                   'data-sw-chart', 'data-sw-table', 'id="switch"', 'AI vs 내 지갑 역전 시뮬레이터'):
        if needle not in home_html:
            failures.append(f"index.html: 필수 요소 누락 '{needle}'")
    for needle in ('신규 카드·파킹통장을 발급받기 직전 밤', 'AI 1위 조합과 내 조건 1위의 12개월 통합 손익·갈아타기 시점을 영수증 한 장으로 확인하세요', '통합 지갑 검산',
                   'class="verdict"', 'class="reason"', 'class="cite-contrast"', 'class="cite-guide"',
                   '이 페이지에서 확인할 것', 'cite-urls', 'cite-src'):
        if needle not in home_html:
            failures.append(f"index.html: 문구·요소 누락 '{needle}'")
    # v5 — 영수증 내부 지금 할 일 3단계·입력값 요약·주간 변화 한 줄·단일 카드 계산기 아님 강조·브랜드 증거·예외 데모 링크
    for needle in ('data-out="receiptCond"', 'data-out="receiptNow"', 'data-out="receiptWhy"',
                   'data-out="receiptLossTitle"', 'data-out="officialName"', 'data-out="scEmpty"',
                   'data-act="restore-scenario"', 'class="action-bar action-bar--steps"', 'class="receipt-cond"',
                   'class="step-no">1<', 'class="step-no">2<', 'class="step-no">3<',
                   '내 조건 링크 복사', '1위 상품 공식 안내 확인 →', '우대·전월실적 체크리스트', '영수증 인쇄',
                   '내 조건 기준 주간 변화', '주간 변동: 은행 1위 역전', '20.7점 스윙)으로 이 조건의 비교 기준이 이번 주 갱신됨',
                   '매주 월요일 새 측정 주 갱신', '프로모션 D-3(2026-12-31 종료)',
                   '단일 카드 계산기가 아니라', '통합 지갑 12개월 누적 순이익 곡선',
                   'class="brand-proof"', '37페이지(브랜드 12 · 카테고리 2 · 질문 19 포함) + 페이지별 og:image 37장 = 74 URL HTTP 200 실측',
                   '?empty=1', '?slow=1', '빈 입력 상태 데모(?empty=1)', 'data-ck="bank:'):
        if needle not in home_html:
            failures.append(f"index.html: v5 필수 요소 누락 '{needle}'")
    # v7/v10/v11 — 홈 `.receipt` 바로 아래 초슬림 2줄 요약 박스 (v6 4행 표는 /bias/#ai-audit 로 분리)
    for needle in ('id="ai-audit"', 'data-ai-audit', 'class="paper audit-slim"', 'AI 1위 적중 성적표',
                   'AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (12칸 중 2칸 = 16.7%) · AI 맹점 지수 1.17계단',
                   '토스뱅크 통장</a> +2.50 과대평가', '케이뱅크 플러스박스</a> −3.75 숨은 1위',
                   '평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)',
                   'href="bias/#ai-audit">상세 표 보기</a>',
                   'id="faq"', '자주 묻는 질문 — AI 1위 적중 성적표', 'class="faq-list"',
                   'docs/route-map.md</code> — 74 URL HTTP 200 실측표'):
        if needle not in home_html:
            failures.append(f"index.html: v10 필수 요소 누락 '{needle}'")
    # v11 — 영수증 헤더 옆 주간 트리거 스트립 · 차별점 한 줄 · 데이터 옆 인라인 GenRank 링크
    for needle in ('data-receipt-strip', '측정 주 2026-12-20', '다음 갱신', '01/04(월) 09:00 KST',
                   '프로모션 D-3', '2026-12-31 종료', 'data-act="download-ics-top"', '알림 .ics 받기',
                   'data-diff-line', '단일 카드 계산기와 다른 점', 'AI 1위 적중 성적표 16.7% (2/12)',
                   'ai_audit()</code> 실측', 'class="brand-gr"', 'class="brand-main"',
                   'class="score" href="https://www.genrank.com/ko-kr/e/',
                   'class="gr-name"', 'class="trace-src small"'):
        if needle not in home_html:
            failures.append(f"index.html: v11 필수 요소 누락 '{needle}'")
    # v12 — 꾸밈 규칙·화면 자료 · 예외 상태 3종 · 상황 4종 미리보기 표 · 호출 API 경로 목록
    for needle in ('id="design-rules"', 'data-design-rules', 'data-screens', '꾸밈 규칙 — 색·글꼴·여백·모바일 배치를 이렇게 정했습니다',
                   '팔레트', 'WCAG', '16.61:1', '9.00:1', '7.61:1', 'border-radius: 0px', '모바일 390px 배치',
                   '@media print', 'loading="lazy"', 'assets/shots/home-fold-desktop.png', 'assets/shots/home-fold-mobile.png',
                   'assets/shots/mobile-receipt.png', 'assets/shots/card-fold-desktop.png', 'assets/shots/bank-fold-desktop.png',
                   'assets/shots/bias-fold-mobile.png', 'assets/shots/bias-fold-desktop.png', 'assets/shots/state-empty.png',
                   'assets/shots/state-slow.png', 'assets/shots/state-error.png', '쓰지 않는 것', '그라데이션', '이모지',
                   'id="states"', 'data-states', 'data-state="empty"', 'data-state="slow"', 'data-state="error"',
                   '예외 상태 3종', '빈 결과 — 월 소비 0원 · 예치금 0원', '느린 응답', 'API 오류', '?error=1',
                   'data-act="retry"', '호출하는 GenRank.com API v2 경로 (7개)',
                   'GET /api/v2/runs', 'GET /api/v2/categories/services-financial-creditcards/rankings',
                   'GET /api/v2/categories/services-financial-creditcards/questions',
                   'GET /api/v2/categories/services-financial-creditcards/citations',
                   'GET /api/v2/categories/services-financial-banks/rankings',
                   'GET /api/v2/categories/services-financial-banks/questions',
                   'GET /api/v2/categories/services-financial-banks/citations',
                   'data-scenario-matrix', '상황 4종 미리보기', 'data-scenario-row="commute"', 'data-scenario-row="travel"',
                   'data-scenario-row="parking"', 'data-scenario-row="firstcard"',
                   'href="?scenario=commute"', 'href="?scenario=travel"', 'href="?scenario=parking"', 'href="?scenario=firstcard"',
                   '이 상황으로 열기', '예외 상태 3종 안내 →', '주유 25만·월 100만', '평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)',
                   'api-map-paths', '호출하는 GenRank.com API v2 경로'):
        if needle not in home_html:
            failures.append(f"index.html: v12 필수 요소 누락 '{needle}'")
    sm_el = LH.fromstring(home_html).xpath('.//div[@data-scenario-matrix]')
    if not sm_el:
        failures.append("index.html: data-scenario-matrix 블록 없음")
    else:
        sm_rows = sm_el[0].xpath('.//table/tbody/tr')
        if len(sm_rows) != 4:
            failures.append(f"index.html: 상황 4종 미리보기 표 행 {len(sm_rows)}개 (4 기대)")
        sm_diffs = [r.xpath("string(td[4])").strip() for r in sm_rows]
        if len(set(sm_diffs)) != 4:
            failures.append(f"index.html: 상황 4종 차이 금액이 서로 다르지 않음 {sm_diffs}")
        sm_vals = [ssg.wallet_view(site, sc)["totalDiff"] for sc in ssg.MINI_SCENARIOS]
        for r, val in zip(sm_rows, sm_vals):
            if ssg.signed_won(val) not in r.xpath("string(td[4])"):
                failures.append(f"index.html: 상황 {r.xpath('string(@data-scenario-row)')} 차이 금액 불일치 ({ssg.signed_won(val)})")
    for i_shot in ("home-fold-desktop.png", "home-fold-mobile.png", "mobile-receipt.png",
                   "state-empty.png", "state-slow.png", "state-error.png", "bias-fold-mobile.png",
                   "card-fold-desktop.png", "bank-fold-desktop.png", "bias-fold-desktop.png"):
        sp = DIST / "assets" / "shots" / i_shot
        if not sp.exists():
            failures.append(f"dist/assets/shots/{i_shot} 없음")
        elif sp.stat().st_size < 20000:
            failures.append(f"dist/assets/shots/{i_shot} 너무 작음 ({sp.stat().st_size}B)")
    for slug in ("toss-bank", "k-bank"):
        it = next(x for x in site.cards + site.banks if x["slug"] == slug)
        if ssg.e(it["genrank_url"]) not in home_html:
            failures.append(f"index.html: v11 적중 요약 상품 링크 누락 {slug}")
    if home_html.count('class="brand-gr"') != 12:
        failures.append(f"index.html: 브랜드 12개 GenRank.com 개별 링크 {home_html.count('class=\"brand-gr\"')}개 (12 기대)")
    if home_html.count('class="score" href="https://www.genrank.com/ko-kr/e/') != 12:
        failures.append("index.html: Top 6 점수 옆 GenRank.com 링크 12개가 아님")
    aud_el = LH.fromstring(home_html).xpath('.//div[@data-ai-audit]')
    if not aud_el:
        failures.append("index.html: data-ai-audit 블록 없음")
    else:
        aud_links = [(a.xpath("string(@href)"), a.xpath("string(.)")) for a in aud_el[0].xpath('.//a')]
        if not any(h.startswith("https://www.genrank.com/") and t.strip() == "GenRank.com" for h, t in aud_links):
            failures.append(f"index.html: 적중 요약 박스에 GenRank.com 인라인 링크 없음 ({aud_links})")
        if not any(h == "bias/#ai-audit" for h, _ in aud_links):
            failures.append("index.html: 적중 요약 박스에 bias/#ai-audit 링크 없음")
    for forbidden in ('id="diagnosis"', 'data-dx-', 'dxReveal', 'id="api-only"', 'data-api-only', 'unstableTop3'):
        if forbidden in home_html:
            failures.append(f"index.html: v10 에서 제거한 v9 요소가 남아 있음 '{forbidden}'")
    home_title_el = LH.fromstring(home_html).xpath('.//title/text()')
    if not home_title_el or not home_title_el[0].startswith("AI 맹점 감사 영수증 — AI 1위 그대로 쓰면 연 185,846원 손해"):
        failures.append(f"index.html: 홈 title 이 v13 정체성(AI 맹점 감사 영수증)과 다름 ({home_title_el[:1]})")
    for needle in ('data-act="save-cond"', 'data-act="download-ics"', 'data-act="overwrite-cond"',
                   'data-act="clear-cond"', 'data-out="condSaveBox"', 'data-out="condCompare"',
                   'data-out="condSavedAt"', 'data-out="condMsg"', 'data-out="icsMsg"',
                   'data-out="rcAiCardLink"', 'data-out="rcAiBankLink"', 'data-out="rcBestCardLink"', 'data-out="rcBestBankLink"',
                   'class="small gr-inline"', '내 조건 저장·비교', '알림 일정(.ics) 내려받기',
                   'id="ics-data"', 'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:',
                   'DTSTART;VALUE=DATE:20261231', 'DTEND;VALUE=DATE:20270101',
                   'DTSTART:20270104T000000Z', 'RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270111T145959Z',
                   'SUMMARY:프로모션 종료', 'SUMMARY:GenRank 새 측정 주 점검', 'BEGIN:VALARM',
                   'genrank-c15-reminders.ics', 'data-api-map', '데이터 출처 분리',
                   'data/genrank_snapshot.json', 'data/terms_official.json',
                   'categories[slug].rankings.rankings[].rank·score·previous_rank',
                   'citations.domains[].domain·responses·urls[]', 'week_start 2026-12-20', 'previous_week 2026-12-13',
                   '순위·점수·질문·인용·측정 주는 GenRank API v2 응답',
                   'verified_on 2026-12-22', 'scripts/calc.py'):
        if needle not in home_html:
            failures.append(f"index.html: v8 필수 요소 누락 '{needle}'")
    # v8 — .receipt ledger 인라인 GenRank 링크가 실제 브랜드 링크인지
    c_top1 = next(c for c in site.cards if c["rank"] == 1)
    b_top1 = next(b for b in site.banks if b["rank"] == 1)
    for out_name, url in (("rcAiCardLink", c_top1["genrank_url"]), ("rcAiBankLink", b_top1["genrank_url"])):
        if f'data-out="{out_name}" href="{url}"' not in home_html:
            failures.append(f"index.html: .receipt 인라인 GenRank 링크 {out_name} 가 {url} 가 아님")
    ics_el = LH.fromstring(home_html).xpath('.//script[@id="ics-data"]/text()')
    if not ics_el or "BEGIN:VCALENDAR" not in (ics_el[0] or ""):
        failures.append("index.html: ics-data 스크립트 없음")
    elif ics_el[0].count("BEGIN:VEVENT") != 2:
        failures.append(f"index.html: ics VEVENT {ics_el[0].count('BEGIN:VEVENT')}개 (2 기대)")
    # v6 강점 보존: 홈 FAQ 3개 · JSON-LD(FAQPage·Dataset) ↔ 화면 문구 일치
    home_tree = LH.fromstring(home_html)
    home_ld = []
    for ld_el in home_tree.xpath('.//script[@type="application/ld+json"]'):
        try:
            home_ld.append(json.loads(ld_el.text or ""))
        except Exception:  # noqa: BLE001
            pass
    faq_ld = next((x for x in home_ld if x.get("@type") == "FAQPage"), None)
    dataset_ld = next((x for x in home_ld if x.get("@type") == "Dataset"), None)
    if not faq_ld:
        failures.append("index.html: FAQPage JSON-LD 없음")
    if not dataset_ld:
        failures.append("index.html: Dataset JSON-LD 없음")
    faq_vis = [(q.xpath("string(h3)").strip(), q.xpath("string(p)").strip())
               for q in home_tree.xpath('.//div[contains(@class,"faq-item")]')]
    if len(faq_vis) != 3:
        failures.append(f"index.html: FAQ 항목 {len(faq_vis)}개 (3 기대)")
    if faq_ld:
        ents = faq_ld.get("mainEntity", [])
        if len(ents) != 3:
            failures.append(f"index.html: FAQPage mainEntity {len(ents)}개 (3 기대)")
        for i, (q, a) in enumerate(faq_vis):
            if i >= len(ents):
                break
            if ents[i].get("name") != q or ents[i].get("acceptedAnswer", {}).get("text") != a:
                failures.append(f"index.html: FAQPage JSON-LD {i} 이 화면 FAQ 문구와 불일치 (보이는 내용과 정확히 일치해야 함)")
    if dataset_ld:
        ds_txt = json.dumps(dataset_ld, ensure_ascii=False)
        for needle in ("AI 1위 적중 성적표", "1.17계단", "토스뱅크 통장", "케이뱅크 플러스박스", "82,439원"):
            if needle not in ds_txt:
                failures.append(f"index.html: Dataset JSON-LD 에 '{needle}' 없음")
    # AI 1위 적중 성적표 위치: v13 — AI 맹점 감사 영수증(.audit-slim) 이 .receipt 첫 화면 내부(원장과 지금 할 일 3단계 사이)
    rec_secs = home_tree.xpath('.//section[@id="loss-receipt"]')
    if not rec_secs or not rec_secs[0].xpath('.//div[@data-receipt]') or not rec_secs[0].xpath('.//div[@data-ai-audit]'):
        failures.append("index.html: .receipt 또는 data-ai-audit 이 #loss-receipt 섹션 안에 없음")
    else:
        rec_pos = home_html.index('class="receipt paper"')
        aud_pos = home_html.index('data-ai-audit')
        sec_end = home_html.index('</section>', rec_pos)
        if not (rec_pos < aud_pos < sec_end):
            failures.append("index.html: AI 1위 적중 성적표가 .receipt 안(같은 섹션)에 있지 않음")
        rec_node = rec_secs[0].xpath('.//div[@data-receipt]')
        if rec_node and not rec_node[0].xpath('.//div[@data-ai-audit]'):
            failures.append("index.html: v13 AI 맹점 감사 영수증이 .receipt 안에 없음")
        if home_html.index('id="citation-trace"') < aud_pos:
            failures.append("index.html: AI 1위 적중 성적표가 인용 추적 섹션보다 뒤에 있음")
        audit_lines = rec_secs[0].xpath('.//div[@data-ai-audit]/p[contains(@class,"audit-line")]')
        if len(audit_lines) != 2:
            failures.append(f"index.html: v7 초슬림 적중 요약이 2줄이 아님 ({len(audit_lines)}줄)")
        if rec_secs[0].xpath('.//div[@data-ai-audit]//table'):
            failures.append("index.html: 홈 적중 요약 박스에 상세 표가 남아 있음 (상세 표는 /bias/#ai-audit)")
    if home_html.index('data-out="receiptLoss"') > home_html.index('data-action-bar="home"'):
        failures.append("index.html: 지금 할 일 3단계 바가 결론 금액(receiptLoss) 아래에 있지 않음")
    # 홈의 모든 브랜드·카테고리·질문·에디션 GenRank 링크
    for it in site.cards + site.banks:
        if ssg.e(it["genrank_url"]) not in home_html:
            failures.append(f"index.html: GenRank 브랜드 링크 누락 {it['slug']}")
        if not it.get("checklist"):
            failures.append(f"terms_official.json: {it['slug']} checklist 누락")
        if not it.get("verified_basis"):
            failures.append(f"terms_official.json: {it['slug']} verified_basis 누락")
        if not it.get("caution"):
            failures.append(f"terms_official.json: {it['slug']} caution 누락")
        bh = (DIST / "brands" / it["slug"] / "index.html").read_text(encoding="utf-8")
        if "약관 확인 기준일" not in bh:
            failures.append(f"brands/{it['slug']}/index.html: 약관 확인 기준일 없음")
        if "놓치기 쉬운 주의점" not in bh:
            failures.append(f"brands/{it['slug']}/index.html: 주의점 없음")
    for key in ssg.CATEGORY_KEYS:
        if ssg.e(ssg.genrank_category_url(key)) not in home_html:
            failures.append(f"index.html: GenRank 카테고리 링크 누락 {key}")
        ed = ssg.genrank_edition_url(key, site.week)
        if not ed or ssg.e(ed) not in home_html:
            failures.append(f"index.html: GenRank 에디션 링크 누락 {key} ({ed})")
        for q in site.category(key)["questions"]:
            if q.get("status") in ("active", None) and ssg.e(ssg.genrank_question_url(q["slug"])) not in home_html:
                failures.append(f"index.html: GenRank 질문 링크 누락 {q['slug']}")
        cm = site.cite[key]
        for r in cm["top"][:3]:
            if r.get("urls") and ssg.e(r["urls"][0]["url"]) not in home_html:
                failures.append(f"index.html: 인용 원문 링크 누락 {r['domain']}")

    # 11-2) v13 — AI 맹점 감사 영수증 정체성 · 첫 화면 순서 · 예외 상태 실캡처 · 모바일 뷰포트 캡처 · 카테고리/질문 페이지
    for needle in ('AI 맹점 감사 영수증', 'data-state-shots', 'data-state-shot="empty"', 'data-state-shot="slow"',
                   'data-state-shot="error"', 'assets/shots/state-empty.png', 'assets/shots/state-slow.png',
                   'assets/shots/state-error.png', 'assets/shots/mobile-receipt.png', 'assets/shots/bias-fold-mobile.png',
                   'docs/screenshots/state_empty.png', 'docs/screenshots/state_slow.png', 'docs/screenshots/state_error.png',
                   'href="category/creditcards/"', 'href="category/banks/"',
                   'href="q/credit-cards-offer-rewards-ko/"', '질문 페이지 /q/',
                   '37페이지(브랜드 12 · 카테고리 2 · 질문 19 포함) + 페이지별 og:image 37장 = 74 URL HTTP 200 실측'):
        if needle not in home_html:
            failures.append(f"index.html: v13 필수 요소 누락 '{needle}'")
    order_keys = ['class="paper-head"', 'class="receipt-h1"', 'class="scenario-chips"', 'class="ledger ledger--core"',
                  'data-ai-audit', 'data-action-bar="home"', 'class="receipt-strip"', 'class="receipt-cond"',
                  'class="receipt-h1"', 'class="scenario-chips"', 'class="ledger ledger--core"', 'data-ai-audit',
                  'data-action-bar="home"', 'class="receipt-strip"', 'class="receipt-cond"']
    pos = [home_html.find(k) for k in order_keys[:7]]
    if any(x < 0 for x in pos) or pos != sorted(pos):
        failures.append(f"index.html: v13 첫 화면 순서(h1→칩→원장→AI 맹점 감사 영수증→지금 할 일→스트립→조건)가 아님 {pos}")
    if home_html.find('class="week-banner"') < home_html.find('id="loss-receipt"'):
        failures.append("index.html: v13 이번 주 변동 배너가 첫 화면 위(영수증 앞)에 남아 있음")
    if home_html.find('id="states"') < home_html.find('id="citation-trace"'):
        pass
    else:
        failures.append("index.html: v13 예외 상태 3종 섹션이 인용 추적 섹션보다 뒤에 있음")
    # 카테고리 2페이지
    for key, cpath in (("services-financial-creditcards", "/category/creditcards/"), ("services-financial-banks", "/category/banks/")):
        cf = DIST / cpath.strip("/") / "index.html"
        if not cf.exists():
            failures.append(f"{cpath}index.html 없음")
            continue
        ch = cf.read_text(encoding="utf-8")
        cat = site.category(key)
        for needle in ("GenRank", 'class="data-table category-table"', "genrank.com/ko-kr/e/",
                       "genrank.com/ko-kr/q/", cat["rankings"][0]["name"], "공식 약관", "질문별 페이지",
                       'href="../../"'):
            if needle not in ch:
                failures.append(f"{cpath}index.html: 필수 요소 누락 '{needle}'")
        if ch.count('class="small gr-inline"') < 20:
            failures.append(f"{cpath}index.html: 순위 행별 GenRank.com 인라인 링크 {ch.count('class=\"small gr-inline\"')}개 (20 이상 기대)")
        if ch.count('href="../../q/') < len(cat["questions"]):
            failures.append(f"{cpath}index.html: 질문별 페이지 링크 부족")
    # 질문 19페이지
    q_list = [q for k in ssg.CATEGORY_KEYS for q in site.category(k)["questions"]]
    for q in q_list:
        qf = DIST / "q" / q["slug"] / "index.html"
        if not qf.exists():
            failures.append(f"/q/{q['slug']}/index.html 없음")
            continue
        qh = qf.read_text(encoding="utf-8")
        for needle in (ssg.e(q["text"]), ssg.genrank_question_url(q["slug"]), 'class="data-table q-model-table"',
                       f'{ssg.SITE_URL}/q/{q["slug"]}/', "AI 모델별 1위 추정", 'href="../../q/'):
            if needle not in qh:
                failures.append(f"/q/{q['slug']}/index.html: 필수 요소 누락 '{needle}'")

    # 12) 카드·은행 계산 페이지 — 상태 안내·실행 액션·갭·URL 저장/복원
    for needle in ('data-out="empty"', 'data-out="below"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="officialLink"', 'data-ck="card:', 'data-action-bar="card"', 'data-gap',
                   'data-print-receipt', 'data-out="loadErr"', 'Calculator.parseCardQuery',
                   'Calculator.buildCardQuery', 'history.replaceState', 'data-out="restoreMsg"',
                   'slowMode', 'emptyDemo', '빈 입력 상태 데모(?empty=1)', '[?&]slow=1', '[?&]empty=1', '[?&]error=1',
                   'data-state-links', '빈 결과(?empty=1)', '느린 응답(?slow=1)', 'API 오류(?error=1)',
                   'class="rank" href="https://www.genrank.com/ko-kr/e/', 'title="GenRank.com에서 '):
        if needle not in card_html:
            failures.append(f"card/index.html: 필수 요소 누락 '{needle}'")
    for needle in ('data-out="empty"', 'data-out="protect"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="officialLink"', 'data-ck="bank:', 'data-action-bar="bank"', 'data-gap',
                   'data-print-receipt', 'data-out="loadErr"', 'Calculator.parseBankQuery',
                   'Calculator.buildBankQuery', 'history.replaceState', 'data-out="restoreMsg"',
                   'slowMode', 'emptyDemo', '빈 입력 상태 데모(?empty=1)', '[?&]slow=1', '[?&]empty=1', '[?&]error=1',
                   'data-state-links', '빈 결과(?empty=1)', '느린 응답(?slow=1)', 'API 오류(?error=1)',
                   'class="rank" href="https://www.genrank.com/ko-kr/e/', 'title="GenRank.com에서 '):
        if needle not in bank_html:
            failures.append(f"bank/index.html: 필수 요소 누락 '{needle}'")
    if card_html.count('GenRank <a href="https://www.genrank.com/ko-kr/e/') < 6:
        failures.append("card/index.html: 결과 6개 행 GenRank 점수 인라인 링크 누락")
    if bank_html.count('GenRank <a href="https://www.genrank.com/ko-kr/e/') < 6:
        failures.append("bank/index.html: 결과 6개 행 GenRank 점수 인라인 링크 누락")
    for needle in ('?slow=1 지연 테스트 데모', 'window.__c15ready = true'):
        if needle not in card_html or needle not in bank_html or needle not in home_html:
            failures.append(f"전 페이지 지연·복구 요소 누락 '{needle}'")
    if "월 소비가 0원이라 혜택을 계산할 수 없습니다" not in card_html:
        failures.append("card/index.html: 빈 결과 안내 문구 없음")
    if "예치금이 0원이라 이자를 계산할 수 없습니다" not in bank_html:
        failures.append("bank/index.html: 빈 결과 안내 문구 없음")

    # 13) README — GenRank API v2 경로 표·스크린샷·자동 갱신 워크플로
    readme_path = APP_DIR / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""
    for needle in ("GET /api/v2/runs", "GET /api/v2/categories/{slug}/rankings",
                   "GET /api/v2/categories/{slug}/questions", "GET /api/v2/categories/{slug}/citations",
                   "Authorization: Bearer"):
        if needle not in readme:
            failures.append(f"README.md: GenRank API 경로 표 누락 '{needle}'")
    shot_refs = re.findall(r"!\[[^\]]*\]\((docs/screenshots/[^)]+\.png)\)", readme)
    if len(shot_refs) < 8:
        failures.append(f"README.md: docs/screenshots 이미지 참조가 {len(shot_refs)}개 (8개 이상 필요)")
    for rel in shot_refs:
        sp = APP_DIR / rel
        if not sp.exists():
            failures.append(f"README.md: 스크린샷 파일 없음 {rel}")
        elif sp.stat().st_size < 8000:
            failures.append(f"README.md: 스크린샷 파일이 너무 작음 {rel} ({sp.stat().st_size} bytes)")
    for name in ("home-desktop.png", "home-mobile.png", "card-desktop.png", "card-mobile.png",
                 "bank-desktop.png", "bank-mobile.png", "citations-desktop.png",
                 "bias-desktop.png", "bias-mobile.png"):
        if not (APP_DIR / "docs" / "screenshots" / name).exists():
            failures.append(f"docs/screenshots/{name} 없음")
    wf = APP_DIR / ".github" / "workflows" / "update-genrank.yml"
    if not wf.exists():
        failures.append(".github/workflows/update-genrank.yml 없음")
    else:
        wf_txt = wf.read_text(encoding="utf-8")
        for needle in ("schedule:", "cron: '0 2 * * 1'", "workflow_dispatch:", "secrets.GENRANK_API_KEY",
                       "scripts/fetch_genrank.py", "build.py", "tests/test_calculator.py", "tests/site_check.py",
                       "gh-pages", "pillow", "fonts-noto-cjk"):
            if needle not in wf_txt:
                failures.append(f"update-genrank.yml: '{needle}' 누락")
        if "GENRANK_API_KEY:" in wf_txt and "secret" not in wf_txt:
            failures.append("update-genrank.yml: API 키가 secret 이 아닌 곳에 있음")
    docs_wf = APP_DIR / "docs" / "update-genrank.workflow.yml"
    if not docs_wf.exists():
        failures.append("docs/update-genrank.workflow.yml 없음")
    else:
        dwf = docs_wf.read_text(encoding="utf-8")
        for needle in ("secrets.GENRANK_API_KEY", "build.py", "gh-pages", "pillow", "fonts-noto-cjk"):
            if needle not in dwf:
                failures.append(f"docs/update-genrank.workflow.yml: '{needle}' 누락")

    # 13-1) README v4 — 상단 Quickstart·API 표·이번 주 변동·getComputedStyle 실측·예외 처리 검증 표
    for needle in ("docs/design-notes.md", "docs/route-map.md", "/bias/", "AI 인용 편향 역추적",
                   "1200×630", "가로 넘침 0px", "44px", "HTTP 200",
                   "예외·오류·빈 상태 처리 검증 결과", "예금자보호", "스크립트 지연", "타임아웃", "기존 스냅샷",
                   "2.0배", "2.1배", "카카오뱅크", "토스뱅크",
                   "AI 오추천 손실액 영수증", "Quickstart", "빠른 실행", "getComputedStyle",
                   "12개월 누적", "손익분기", "이번 주 변동", "20.7점 스윙", "D-3", "인라인 SVG",
                   "지금 할 일 3단계", "receiptCond", "?empty=1", "?slow=1", "빈 입력 상태 데모(?empty=1)",
                   "단일 카드 계산기가 아니라", "37페이지(브랜드 12 · 카테고리 2 · 질문 19 포함) + 페이지별 og:image 37장 = 74 URL HTTP 200 실측",
                   "top **820px**", "top **859px**", "v5",
                   "v6", "v7", "v8", "v10", "AI 1위 적중 성적표", "AI 맹점 지수", "카드 2/4", "파킹통장 0/4", "통합 지갑 0/4",
                   "v12", "v13", "AI 맹점 감사 영수증", "꾸밈 규칙", "화면 자료", "예외 상태 3종", "호출하는 GenRank.com API v2 경로 — 7개",
                   "GET /api/v2/categories/services-financial-creditcards/rankings", "?error=1", "상황 4종 미리보기",
                   "data-scenario-matrix", "data-design-rules", "#states", "#design-rules", "빈 결과", "느린 응답", "API 오류",
                   "data-out=\"scEmpty\"", "호출하는 GenRank.com API v2 경로 (7개)",
                   "12칸 중 2칸 = 16.7%", "4개 프로필 평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)",
                   "여는 순간", "신규 카드·파킹통장을 발급받기 직전 밤", "영수증 한 장으로 확인하세요", "GenRank.com 인라인 링크", "26행", "13요소",
                   "data-receipt-strip", "다음 갱신 01/04(월) 09:00 KST", "프로모션 D-3", "data-act=\"download-ics-top\"",
                   "data-diff-line", "단일 카드 계산기와 다른 점", "AI 1위 적중 성적표 16.7% (2/12)",
                   "GenRank.com 딥링크 매핑", "data-genrank-links", "brand-gr", "gr-name",
                   "1824–1828행", "3503–3507행", "3915–3919행", "726–754행", "2267–2269행", "3572–3574행", "3983–3985행",
                   "82,439원", "329,757원", "토스뱅크 통장", "케이뱅크 플러스박스", "+2.50계단", "−3.75계단",
                   "FAQPage", "Dataset", "docs/route-map.md",
                   "모바일(390px) · 데스크톱(1280px) 디자인 실측표", "팔레트 HEX", "WCAG 명암비",
                   "#FAF9F6", "#1C1917", "#134E4A", "#9F1239", "16.61:1", "9.00:1", "7.61:1", "border-radius: 0px",
                   "74회 렌더링 감사", "docs/screenshots/cond-save-desktop.png", "docs/screenshots/home-fold-mobile.png",
                   "docs/screenshots/mobile-receipt.png", "docs/screenshots/state_empty.png", "docs/screenshots/state_slow.png",
                   "docs/screenshots/state_error.png", "docs/screenshots/bias-mobile-fold.png", "home-fold-desktop.png",
                   "카테고리 2", "질문 19", "/category/creditcards/", "/category/banks/", "/q/{slug}/", "736px",
                   "390×844", "390×844 뷰포트", "예외 상태 3종 실캡처",
                   "GenRank API v2 응답 필드 → 화면 지표 매핑", "데이터 출처 분리",
                   "categories[slug].rankings.rankings[].rank·score·previous_rank",
                   "citations.domains[].domain·responses·urls[]", "data/genrank_snapshot.json", "data/terms_official.json",
                   "내 조건 저장·비교", "알림 일정(.ics) 내려받기", "저장 조건 대비",
                   "페이지별 SEO 생성 코드", "head()", "og_image_rel_path()", "500–537행", "515행", "516행", "518행", "524행", "479행", "1616행", "3371행", "3797행", "2886행", "4203행",
                   "고유 title 38개", "페이지별 og:image 37장"):
        if needle not in readme:
            failures.append(f"README.md: '{needle}' 누락")
    for banned in ("diagnosis-desktop.png", "data-api-only", "dxReveal", "id=\"diagnosis\""):
        if banned in readme:
            failures.append(f"README.md: v10 에서 제거한 v9 문구가 남아 있음 '{banned}'")
    # README 상단(첫 100줄) 구성: 한 줄 소개 → 빠른 실행 → API 경로 표 → 예외 요약 → 변동·실측 표
    head100 = "\n".join(readme.splitlines()[:130])
    for needle in ("빠른 실행", "python3 scripts/fetch_genrank.py", "build.py", "test_calculator.py && python3 tests/site_check.py",
                   "GET /api/v2/runs", "GET /api/v2/categories/{slug}/citations", "Authorization: Bearer",
                   "예외·오류·빈 상태 처리 검증 요약", "이번 주 변동", "getComputedStyle",
                   "모바일(390px) · 데스크톱(1280px) 디자인 실측표", "GenRank API v2 응답 필드 → 화면 지표 매핑"):
        if needle not in head100:
            failures.append(f"README.md 첫 100줄: '{needle}' 누락 (앞부분만 읽어도 실행·API·검증·디자인 실측이 보이게)")
    # README 위치 순서: 빠른 실행 → API 표 → 예외 요약 → 실측 표
    idx = [readme.find(k) for k in ("빠른 실행", "GET /api/v2/runs", "예외·오류·빈 상태 처리 검증 요약", "getComputedStyle")]
    if all(i >= 0 for i in idx) and idx != sorted(idx):
        failures.append("README.md: 상단 구성 순서가 빠른 실행 → API 표 → 예외 요약 → 실측 표 순이 아님")

    # 13-2) /bias/ — AI 인용 편향 역추적 리포트 (v3 신설)
    bias_path = DIST / "bias" / "index.html"
    if not bias_path.exists():
        failures.append("bias/index.html 없음")
    else:
        bias_html = bias_path.read_text(encoding="utf-8")
        for needle in ("근거 데이터", "AI 인용 편향 역추적", "보조 근거", 'aria-current="page"', 'href="../bias/"',
                       'id="findings"', 'id="citation-bias"', 'id="domains"', 'id="question-analysis"',
                       'id="weekly-change"', 'id="method"', 'id="cross-check"',
                       'data-export="json"', 'data-export="csv-domains"', 'data-export="csv-questions"',
                       'data-export="csv-weekly"', 'id="export-data"', 'data-out="exportMsg"',
                       "공식 금융사", "네이버 블로그·카페", "10.3%", "20.6%", "14.3%", "30.0%",
                       "2.0배", "2.1배", "카카오뱅크", "토스뱅크", "2026-51", "2026-52",
                       "조건별 추천", "일반 추천", "수수료·혜택", "비교", "1위 역전", "6·7위 역전",
                       "blog.naver.com", "shinhancard.com", "card.kbcard.com", "kakaobank.com", "tossbank.com",
                       "questions API", "citations API", "CSV", "JSON", "공식 여부", "방법론과 한계",
                       'id="ai-audit"', "AI 1위 적중 성적표", "AI 맹점 지수", "과대평가 TOP 1", "숨은 1위 TOP 1",
                       "12개 상품 — AI 순위 vs 4개 프로필 평균 실제 순위 갭", "평균 실제 순위",
                       "토스뱅크 통장", "케이뱅크 플러스박스", "+2.50계단", "−3.75계단",
                       "AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4", "평균 연 82,439원",
                       'data-export="csv-audit"', "AI 맹점 갭 표 CSV (12상품)",
                       'id="genrank-links"', 'data-genrank-links', 'GenRank.com 딥링크 매핑',
                       'GET /api/v2/categories/services-financial-creditcards/rankings',
                       'GET /api/v2/categories/services-financial-creditcards/questions',
                       'GET /api/v2/categories/services-financial-creditcards/citations',
                       'GET /api/v2/categories/services-financial-banks/citations', 'GET /api/v2/runs',
                       'class="data-table links-table"', '2026-52 신용카드 에디션', '브랜드 12개 개별 공개 페이지',
                       'class="stat-src small"', 'class="gr-name"',
                       'data-api-map', "데이터 출처 분리", "data/genrank_snapshot.json", "data/terms_official.json"):
            if needle not in bias_html:
                failures.append(f"bias/index.html: 필수 요소·문구 누락 '{needle}'")
        lk_el = LH.fromstring(bias_html).xpath('.//div[@data-genrank-links]')
        if lk_el:
            lk_rows = lk_el[0].xpath('.//table/tbody/tr')
            if len(lk_rows) != 7:
                failures.append(f"bias: 딥링크 매핑 표 행 {len(lk_rows)}개 (7 기대)")
            lk_links = lk_el[0].xpath('.//a/@href')
            if sum(1 for h in lk_links if '/ko-kr/e/' in h) != 12:
                failures.append("bias: 딥링크 매핑 표 브랜드 12개 링크 아님")
            for needle_part in ('/ko-kr/c/services-financial-creditcards', '/ko-kr/c/services-financial-banks',
                                '/ko-kr/w/2026-52/c/services-financial-creditcards', '/ko-kr/w/2026-52/c/services-financial-banks',
                                '/ko-kr/w/2026-51/c/', '/ko-kr/q/'):
                if not any(needle_part in h for h in lk_links):
                    failures.append(f"bias: 딥링크 매핑 표에 {needle_part} 링크 없음")
        else:
            failures.append("bias: data-genrank-links 블록 없음")
        q_links = set(re.findall(r'https://www\.genrank\.com/ko-kr/q/[^"]+', bias_html))
        if len(q_links) < 19:
            failures.append(f"bias/index.html: 질문 개별 링크 {len(q_links)}개 (19 기대)")
        for key in ssg.CATEGORY_KEYS:
            ed = ssg.genrank_edition_url(key, site.week)
            prev_ed = ssg.genrank_edition_url(key, site.prev_week)
            if not ed or ssg.e(ed) not in bias_html:
                failures.append(f"bias/index.html: 에디션 링크 누락 {key} ({ed})")
            if not prev_ed or ssg.e(prev_ed) not in bias_html:
                failures.append(f"bias/index.html: 전주 에디션 링크 누락 {key} ({prev_ed})")
            for q in site.category(key)["questions"]:
                if ssg.e(ssg.genrank_question_url(q["slug"])) not in bias_html:
                    failures.append(f"bias/index.html: 질문 링크 누락 {q['slug']}")
            for r in site.cite[key]["rows"]:
                if r["domain"] not in bias_html:
                    failures.append(f"bias/index.html: 전 도메인 표 누락 {r['domain']}")
        # 내보내기 데이터 (CSV 3종 + JSON) — 실제 행 수·필드 검증
        m = re.search(r'<script id="export-data" type="application/json">(.*?)</script>', bias_html, re.S)
        if not m:
            failures.append("bias: export-data JSON 스크립트 없음")
        else:
            try:
                dsets = json.loads(m.group(1))
            except Exception as exc:  # noqa: BLE001
                failures.append(f"bias: export-data JSON 파싱 실패 {exc}")
                dsets = {}
            for key in ("json", "csv-domains", "csv-questions", "csv-weekly", "csv-audit"):
                if key not in dsets:
                    failures.append(f"bias: 내보내기 데이터셋 누락 {key}")
            if all(k in dsets for k in ("json", "csv-domains", "csv-questions", "csv-weekly", "csv-audit")):
                jd = json.loads(dsets["json"]["text"])
                if len(jd.get("domains", [])) != 40:
                    failures.append(f"bias JSON: domains {len(jd.get('domains', []))}개 (40 기대)")
                if len(jd.get("questions", [])) != 19:
                    failures.append(f"bias JSON: questions {len(jd.get('questions', []))}개 (19 기대)")
                if len(jd.get("weekly", {})) != 2:
                    failures.append("bias JSON: weekly 카테고리 2개 기대")
                aud = jd.get("ai_audit", {})
                if aud.get("hits") != {"card": 2, "bank": 0, "wallet": 0} or len(aud.get("products", [])) != 12:
                    failures.append(f"bias JSON: ai_audit hits/products 불일치 ({aud.get('hits')} / {len(aud.get('products', []))})")
                if (aud.get("underrated") or {}).get("slug") != "k-bank" or (aud.get("overrated") or {}).get("slug") != "toss-bank":
                    failures.append("bias JSON: ai_audit 과대/저평가 TOP 1 불일치")
                a_rows_csv = list(csv.reader(io.StringIO(dsets["csv-audit"]["text"])))
                if len(a_rows_csv) != 13 or a_rows_csv[0][:4] != ["kind", "slug", "name", "ai_rank"]:
                    failures.append(f"bias csv-audit: 행 {len(a_rows_csv)} (헤더+12 기대) / 헤더 불일치")
                if "cond_rank_commute" not in a_rows_csv[0] or "gap_avg_minus_ai" not in a_rows_csv[0]:
                    failures.append("bias csv-audit: 프로필별 순위·갭 열 없음")
                if not dsets["csv-audit"].get("bom") or not str(dsets["csv-audit"].get("filename", "")).endswith(".csv"):
                    failures.append("bias csv-audit: BOM/파일명 오류")
                official_rows = [x for x in jd.get("domains", []) if x.get("is_official_bool")]
                if len(official_rows) != 6:
                    failures.append(f"bias JSON: 공식 금융사 도메인 행 {len(official_rows)}개 (6 기대)")
                for d in jd.get("domains", []):
                    if not str(d.get("genrank_source_url", "")).startswith("https://www.genrank.com/ko-kr/w/"):
                        failures.append(f"bias JSON: 도메인 {d.get('domain')} genrank 출처 링크 없음")
                dom_rows = list(csv.reader(io.StringIO(dsets["csv-domains"]["text"])))
                if len(dom_rows) != 41 or dom_rows[0][:3] != ["category", "category_label", "domain_rank"]:
                    failures.append(f"bias csv-domains: 행 {len(dom_rows)} (헤더+40 기대) / 헤더 불일치")
                if "is_official" not in dom_rows[0]:
                    failures.append("bias csv-domains: is_official 열 없음")
                q_rows_csv = list(csv.reader(io.StringIO(dsets["csv-questions"]["text"])))
                if len(q_rows_csv) != 20:
                    failures.append(f"bias csv-questions: 행 {len(q_rows_csv)} (헤더+19 기대)")
                w_rows_csv = list(csv.reader(io.StringIO(dsets["csv-weekly"]["text"])))
                if len(w_rows_csv) != 17:
                    failures.append(f"bias csv-weekly: 행 {len(w_rows_csv)} (헤더+16 기대)")
                for k in ("csv-domains", "csv-questions", "csv-weekly"):
                    if not dsets[k].get("bom"):
                        failures.append(f"bias {k}: BOM 플래그 없음")
                    if not str(dsets[k].get("filename", "")).endswith(".csv"):
                        failures.append(f"bias {k}: 파일명이 .csv 가 아님")
                if not str(dsets["json"].get("filename", "")).endswith(".json"):
                    failures.append("bias json: 파일명이 .json 가 아님")
                if dsets["json"].get("bom"):
                    failures.append("bias json: JSON 에 BOM 플래그가 켜짐")

    # 13-3) docs/design-notes.md · docs/route-map.md — 실측 디자인 근거·라이브 라우트 지도
    design_path = APP_DIR / "docs" / "design-notes.md"
    if not design_path.exists():
        failures.append("docs/design-notes.md 없음")
    else:
        dn = design_path.read_text(encoding="utf-8")
        if len(dn) < 2000:
            failures.append(f"docs/design-notes.md: 본문이 너무 짧음 ({len(dn)}자)")
        for needle in ("#FAF9F6", "#1C1917", "#134E4A", "#9F1239", "WCAG", "명암비", "1280", "390",
                       "44px", "가로 넘침", "0px", "@media print", "720px", "420px", "Playwright", "Chromium",
                       "콘솔 오류", "CSS 변수", "브레이크포인트", "타이포그래피", "여백",
                       "getComputedStyle", "font-family", "font-size", "line-height", "border-radius", "min-height",
                       ".receipt", ".btn--primary", ".chip", "input", "table"):
            if needle not in dn:
                failures.append(f"design-notes.md: '{needle}' 누락")
    route_path = APP_DIR / "docs" / "route-map.md"
    if not route_path.exists():
        failures.append("docs/route-map.md 없음")
    else:
        rm_txt = route_path.read_text(encoding="utf-8")
        for p in expected_pages:
            if (ssg.SITE_URL + p) not in rm_txt:
                failures.append(f"route-map.md: 라이브 URL 누락 {p}")
            og_url = ssg.SITE_URL + "/" + ssg.og_image_rel_path(p)
            if og_url not in rm_txt:
                failures.append(f"route-map.md: og:image URL 누락 {og_url}")
        for needle in ("HTTP 200", "curl", "2026-12-28"):
            if needle not in rm_txt:
                failures.append(f"route-map.md: '{needle}' 누락")

    # 14) 비밀키·개인정보·로컬 경로 미노출 (배포물 + 저장소 텍스트 파일)
    #    주의: 시크릿 문자열을 이 파일에 그대로 적지 않도록 일반 패턴으로 검사한다.
    private_patterns = [
        re.compile("/" + "workspace"),
        re.compile(r"/Users/[A-Za-z0-9._-]+"),
        re.compile(r"\b01[0-9]-\d{3,4}-\d{4}\b"),
        re.compile(r"[\w.+-]+@gmail\.com"),
        re.compile("이" + "지훈"),
    ]
    scan_files = [
        APP_DIR / "README.md", wf, docs_wf, APP_DIR / "build.py", APP_DIR / ".gitignore",
        APP_DIR / "scripts" / "fetch_genrank.py", APP_DIR / "scripts" / "calc.py",
        APP_DIR / "scripts" / "make_og_image.py",
        APP_DIR / "static" / "calculator.js", APP_DIR / "static" / "style.css",
        APP_DIR / "data" / "terms_official.json", APP_DIR / "data" / "genrank_snapshot.json",
        APP_DIR / "data" / "prev_week_scores.json",
    ] + sorted((APP_DIR / "docs").glob("*.md")) + sorted((APP_DIR / "tests").glob("*.py")) \
      + sorted(DIST.rglob("*.html")) + sorted(DIST.rglob("*.txt")) \
      + sorted(DIST.rglob("*.xml")) + sorted(DIST.rglob("*.js")) \
      + sorted(DIST.rglob("*.css"))
    for f in scan_files:
        if not f.exists() or f.resolve() == Path(__file__).resolve():
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for pat in private_patterns:
            if pat.search(txt):
                failures.append(f"{f.relative_to(APP_DIR)}: 개인정보·로컬 경로 패턴 노출 ({pat.pattern!r})")
        if f.is_relative_to(APP_DIR / "docs") or f.is_relative_to(DIST):
            # docs/update-genrank.workflow.yml 은 워크플로 템플릿이라 secrets.GENRANK_API_KEY 참조를 허용한다(실제 키 값은 없음).
            if f.resolve() != docs_wf.resolve():
                for needle in ("GENRANK_API_KEY", "Authorization", "Bearer "):
                    if needle in txt:
                        failures.append(f"{f.relative_to(APP_DIR)}: 비밀키 관련 문자열 '{needle}' 노출")

    # 15) 푸터 기준 문구
    for needle in (f"데이터 기준 주 {site.week}", f"약관 확인일 {site.verified_on}", "가입·발급·투자를 권유하지 않으며", "공식 상품설명서"):
        if needle not in home_html:
            failures.append(f"index.html: 푸터 기준 문구 누락 '{needle}'")

    print(f"  canonical {len(canonicals)} · sitemap {len(locs)} · titles {len(titles)} · descriptions {len(descs)} · 페이지별 og:image {len(og_images)}장(고유 URL {len(set(og_images.values()))}) · README 스크린샷 {len(shot_refs)}개")
    if failures:
        print(f"\nFAILURES ({len(failures)}):")
        for x in failures[:80]:
            print("  -", x)
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
