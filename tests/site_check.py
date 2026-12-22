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

    # 10) 브랜드 페이지 12개 라우트 + 질문별 GenRank 링크
    for it in site.cards + site.banks:
        if not (DIST / "brands" / it["slug"] / "index.html").exists():
            failures.append(f"brands/{it['slug']}/index.html 없음")
        else:
            bh = (DIST / "brands" / it["slug"] / "index.html").read_text(encoding="utf-8")
            if "genrank.com/ko-kr/q/" not in bh:
                failures.append(f"brands/{it['slug']}/index.html: GenRank 질문 링크 없음")
            if "genrank.com/ko-kr/e/" not in bh:
                failures.append(f"brands/{it['slug']}/index.html: GenRank 브랜드 링크 없음")

    # 11) 홈 — 첫 화면 미니 검산기·AI 인용 편향 역추적·실행 액션·질문 링크
    home_html = (DIST / "index.html").read_text(encoding="utf-8")
    for needle in ('data-minicalc', 'data-scenario="commute"', 'data-scenario="travel"', 'data-scenario="parking"',
                   'data-scenario="firstcard"', 'data-out="scVerdict"', 'data-out="scBestTotalNet"',
                   'data-out="scTotalDiff"', 'data-out="scReason"', 'data-action-bar="home"',
                   'class="trace-grid"', 'AI 인용 편향 역추적', '종료 예정 프로모션', '매주 일요일',
                   'id="citation-trace"', 'id="questions"', 'data-ck-group="shinhan-deep-oil"',
                   'data-print-receipt', 'data-out="loadErr"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="loadErrMsg"', 'window.__c15fail'):
        if needle not in home_html:
            failures.append(f"index.html: 필수 요소 누락 '{needle}'")
    for needle in ('신규 카드 발급 직전', '파킹통장 갈아타기 직전', '10초 만에 검산', '통합 지갑 검산',
                   'class="verdict"', 'class="reason"', 'class="cite-contrast"', 'class="cite-guide"',
                   '이 페이지에서 확인할 것', 'cite-urls', 'cite-src'):
        if needle not in home_html:
            failures.append(f"index.html: 문구·요소 누락 '{needle}'")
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

    # 12) 카드·은행 계산 페이지 — 상태 안내·실행 액션·갭·URL 저장/복원
    for needle in ('data-out="empty"', 'data-out="below"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="officialLink"', 'data-ck="card:', 'data-action-bar="card"', 'data-gap',
                   'data-print-receipt', 'data-out="loadErr"', 'Calculator.parseCardQuery',
                   'Calculator.buildCardQuery', 'history.replaceState', 'data-out="restoreMsg"'):
        if needle not in card_html:
            failures.append(f"card/index.html: 필수 요소 누락 '{needle}'")
    for needle in ('data-out="empty"', 'data-out="protect"', 'data-act="copy-link"', 'data-act="print"',
                   'data-out="officialLink"', 'data-ck="bank:', 'data-action-bar="bank"', 'data-gap',
                   'data-print-receipt', 'data-out="loadErr"', 'Calculator.parseBankQuery',
                   'Calculator.buildBankQuery', 'history.replaceState', 'data-out="restoreMsg"'):
        if needle not in bank_html:
            failures.append(f"bank/index.html: 필수 요소 누락 '{needle}'")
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
    if len(shot_refs) < 6:
        failures.append(f"README.md: docs/screenshots 이미지 참조가 {len(shot_refs)}개 (6개 이상 필요)")
    for rel in shot_refs:
        sp = APP_DIR / rel
        if not sp.exists():
            failures.append(f"README.md: 스크린샷 파일 없음 {rel}")
        elif sp.stat().st_size < 8000:
            failures.append(f"README.md: 스크린샷 파일이 너무 작음 {rel} ({sp.stat().st_size} bytes)")
    for name in ("home-desktop.png", "home-mobile.png", "card-desktop.png", "card-mobile.png",
                 "bank-desktop.png", "bank-mobile.png", "citations-desktop.png"):
        if not (APP_DIR / "docs" / "screenshots" / name).exists():
            failures.append(f"docs/screenshots/{name} 없음")
    wf = APP_DIR / ".github" / "workflows" / "update-genrank.yml"
    if not wf.exists():
        failures.append(".github/workflows/update-genrank.yml 없음")
    else:
        wf_txt = wf.read_text(encoding="utf-8")
        for needle in ("schedule:", "cron: '0 2 * * 1'", "workflow_dispatch:", "secrets.GENRANK_API_KEY",
                       "scripts/fetch_genrank.py", "build.py", "tests/test_calculator.py", "tests/site_check.py",
                       "gh-pages"):
            if needle not in wf_txt:
                failures.append(f"update-genrank.yml: '{needle}' 누락")
        if "GENRANK_API_KEY:" in wf_txt and "secret" not in wf_txt:
            failures.append("update-genrank.yml: API 키가 secret 이 아닌 곳에 있음")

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
        APP_DIR / "README.md", wf, APP_DIR / "build.py", APP_DIR / ".gitignore",
        APP_DIR / "scripts" / "fetch_genrank.py", APP_DIR / "scripts" / "calc.py",
        APP_DIR / "static" / "calculator.js", APP_DIR / "static" / "style.css",
        APP_DIR / "data" / "terms_official.json", APP_DIR / "data" / "genrank_snapshot.json",
    ] + sorted((APP_DIR / "tests").glob("*.py")) + sorted(DIST.rglob("*.html")) + sorted(DIST.rglob("*.txt")) \
      + sorted(DIST.rglob("*.xml")) + sorted(DIST.rglob("*.js")) + sorted(DIST.rglob("*.css"))
    for f in scan_files:
        if not f.exists() or f.resolve() == Path(__file__).resolve():
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for pat in private_patterns:
            if pat.search(txt):
                failures.append(f"{f.relative_to(APP_DIR)}: 개인정보·로컬 경로 패턴 노출 ({pat.pattern!r})")
        if f.is_relative_to(APP_DIR / "docs") or f.is_relative_to(DIST):
            for needle in ("GENRANK_API_KEY", "Authorization", "Bearer "):
                if needle in txt:
                    failures.append(f"{f.relative_to(APP_DIR)}: 비밀키 관련 문자열 '{needle}' 노출")

    # 15) 푸터 기준 문구
    for needle in (f"데이터 기준 주 {site.week}", f"약관 확인일 {site.verified_on}", "가입·발급·투자를 권유하지 않으며", "공식 상품설명서"):
        if needle not in home_html:
            failures.append(f"index.html: 푸터 기준 문구 누락 '{needle}'")

    print(f"  canonical {len(canonicals)} · sitemap {len(locs)} · titles {len(titles)} · descriptions {len(descs)} · README 스크린샷 {len(shot_refs)}개")
    if failures:
        print(f"\nFAILURES ({len(failures)}):")
        for x in failures[:80]:
            print("  -", x)
        return 1
    print("SITE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
