#!/usr/bin/env python3
"""빌드 산출물(dist) 정적 검증 — SEO 메타, 내부 링크, 필수 문구, 금지 요소, 비밀키 미노출.

실행: python3 genrank_c15/app/tests/site_check.py
"""
from __future__ import annotations

import json
import re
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
        if og_image and not og_image[0].endswith("/og-image.png"):
            failures.append(f"{rel}: og:image 가 og-image.png 가 아님: {og_image[0]}")
        can = tree.xpath('.//head/link[@rel="canonical"]/@href')
        if not can:
            failures.append(f"{rel}: canonical 없음")
        else:
            if not is_404:
                canonicals.add(can[0])
            if not can[0].startswith(ssg.SITE_URL):
                failures.append(f"{rel}: canonical 이 SITE_URL 밖: {can[0]}")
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
    if len(locs) != 15:
        failures.append(f"sitemap URL 개수 {len(locs)} (15 기대)")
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

    # 9) 공식 출처 링크가 카드/은행 페이지에 모두 존재
    for it in site.cards:
        if ssg.e(it["official_url"]) not in card_html:
            failures.append(f"card/index.html: 공식 링크 누락 {it['slug']}")
        if ssg.e(it["genrank_url"]) not in card_html:
            failures.append(f"card/index.html: GenRank 원본 링크 누락 {it['slug']}")
    for it in site.banks:
        if ssg.e(it["official_url"]) not in bank_html:
            failures.append(f"bank/index.html: 공식 링크 누락 {it['slug']}")
        if ssg.e(it["genrank_url"]) not in bank_html:
            failures.append(f"bank/index.html: GenRank 원본 링크 누락 {it['slug']}")

    # 10) 브랜드 페이지 12개 라우트
    for it in site.cards + site.banks:
        if not (DIST / "brands" / it["slug"] / "index.html").exists():
            failures.append(f"brands/{it['slug']}/index.html 없음")

    # 11) 홈 히어로 이동 버튼·반전 요약·브랜드 주의점·기준일
    home_html = (DIST / "index.html").read_text(encoding="utf-8")
    for needle in ('class="hero-actions"', "내 소비로 카드 검산하기 →", "내 예치금으로 은행 검산하기 →",
                   'class="verdict"', 'class="reason"', 'class="cite-contrast"', 'class="cite-guide"',
                   "이 페이지에서 확인할 것"):
        if needle not in home_html:
            failures.append(f"index.html: 필수 요소 누락 '{needle}'")
    for it in site.cards + site.banks:
        if not it.get("verified_basis"):
            failures.append(f"terms_official.json: {it['slug']} verified_basis 누락")
        if not it.get("caution"):
            failures.append(f"terms_official.json: {it['slug']} caution 누락")
        bh = (DIST / "brands" / it["slug"] / "index.html").read_text(encoding="utf-8")
        if "약관 확인 기준일" not in bh:
            failures.append(f"brands/{it['slug']}/index.html: 약관 확인 기준일 없음")
        if "놓치기 쉬운 주의점" not in bh:
            failures.append(f"brands/{it['slug']}/index.html: 주의점 없음")

    # 12) 푸터 기준 문구
    for needle in (f"데이터 기준 주 {site.week}", f"약관 확인일 {site.verified_on}", "가입·발급·투자를 권유하지 않으며", "공식 상품설명서"):
        if needle not in home_html:
            failures.append(f"index.html: 푸터 기준 문구 누락 '{needle}'")

    print(f"  canonical {len(canonicals)} · sitemap {len(locs)} · titles {len(titles)} · descriptions {len(descs)}")
    if failures:
        print(f"\nFAILURES ({len(failures)}):")
        for x in failures[:80]:
            print("  -", x)
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
