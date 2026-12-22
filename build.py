#!/usr/bin/env python3
"""AI 1위 영수증 — 정적 사이트 생성기 (SSG, 표준 라이브러리만 사용)

사용:
    python3 genrank_c15/app/build.py

입력:
    genrank_c15/app/data/genrank_snapshot.json  (scripts/fetch_genrank.py 가 생성)
    genrank_c15/app/data/terms_official.json    (공식 약관 검증표)
    genrank_c15/app/static/{style.css,calculator.js,og-image.png}
출력:
    genrank_c15/app/dist/  (index.html, card/, bank/, brands/*/, assets/, robots.txt, sitemap.xml, og-image.png)

환경변수(선택):
    SITE_URL   배포 페이지의 전체 기준 URL (기본값 https://genrank-c15.pages.dev).
               예: GitHub Pages 프로젝트 페이지 → https://<user>.github.io/<repo>
               canonical·OG·JSON-LD·robots·sitemap 에 사용한다.
    BASE_PATH  사이트가 루트가 아닌 서브경로에 배포될 때의 경로 접두사 (예: /ai-rank-receipt).
               비워 두면 SITE_URL 의 경로 성분에서 자동으로 추출한다.
               서브경로에서 절대경로(/)가 깨지지 않도록 404.html 등 루트 기준 링크에 적용된다.

예(In GitHub Pages):
    SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" \
    BASE_PATH="/ai-rank-receipt" python3 genrank_c15/app/build.py
"""
from __future__ import annotations

import html
import json
import os
import shutil
import sys
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
STATIC_DIR = APP_DIR / "static"
DIST_DIR = APP_DIR / "dist"

sys.path.insert(0, str(APP_DIR / "scripts"))
import calc  # noqa: E402

def _norm_base(value: str | None) -> str:
    """'/ai-rank-receipt/' → '/ai-rank-receipt', '/' 또는 '' → '' (루트 배포)."""
    cleaned = (value or "").strip().strip("/")
    return f"/{cleaned}" if cleaned else ""


_SITE_URL_ENV = os.environ.get("SITE_URL", "").strip().rstrip("/")
BASE_PATH = _norm_base(os.environ.get("BASE_PATH", ""))
if not BASE_PATH and _SITE_URL_ENV:
    BASE_PATH = _norm_base(urllib.parse.urlsplit(_SITE_URL_ENV).path)
SITE_URL = _SITE_URL_ENV or "https://genrank-c15.pages.dev"
if BASE_PATH and not (SITE_URL == BASE_PATH or SITE_URL.endswith(BASE_PATH)):
    SITE_URL = SITE_URL + BASE_PATH
GENRANK_BASE = "https://www.genrank.com"
SITE_NAME = "AI 1위 영수증"
CATEGORY_KEYS = ["services-financial-creditcards", "services-financial-banks"]
CATEGORY_LABEL = {"services-financial-creditcards": "신용카드", "services-financial-banks": "은행 및 뱅킹"}
CATEGORY_SHORT = {"services-financial-creditcards": "신용카드", "services-financial-banks": "은행·뱅킹"}

TYPE_KO = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "디렉터리",
    "shopping": "쇼핑", "media": "언론", "reference": "레퍼런스", "public": "공공", "other": "기타",
}


# ────────────────────────────── 기본 헬퍼 ──────────────────────────────

def e(value) -> str:
    return html.escape(str(value), quote=True)


def won(n) -> str:
    return f"{int(round(n)):,}원"


def signed_won(n) -> str:
    n = int(round(n))
    if n > 0:
        return f"+{n:,}원"
    if n < 0:
        return "−" + f"{abs(n):,}원"
    return "0원"


def delta_cls(n) -> str:
    if n > 0:
        return "delta-plus"
    if n < 0:
        return "delta-minus"
    return "delta-zero"


def rank_change(prev, cur) -> tuple[str, str]:
    if prev is None:
        return ("전주 순위 없음", "delta-zero")
    if prev == cur:
        return (f"전주 {prev}위 → {cur}위 (변동 없음)", "delta-zero")
    if cur < prev:
        return (f"전주 {prev}위 → {cur}위 (▲{prev - cur})", "delta-plus")
    return (f"전주 {prev}위 → {cur}위 (▼{cur - prev})", "delta-minus")


def genrank_category_url(key: str) -> str:
    return f"{GENRANK_BASE}/ko-kr/c/{key}"


def genrank_brand_url(genrank_slug: str) -> str:
    return f"{GENRANK_BASE}/ko-kr/e/{urllib.parse.quote(genrank_slug)}"


def genrank_question_url(question_slug: str) -> str:
    return f"{GENRANK_BASE}/ko-kr/q/{urllib.parse.quote(question_slug)}"


def genrank_edition_code(week_start: str | None) -> str | None:
    """측정 주(일요일 시작) → GenRank 에디션 코드(예: 2026-12-20 → 2026-52).

    GenRank 에디션은 일요일부터 시작하는 측정 주를 다음 날(월요일)의 ISO 주 번호로 표기한다
    (2026-12-20 → /ko-kr/w/2026-52/c/<category>).
    """
    if not week_start:
        return None
    try:
        d = date.fromisoformat(week_start) + timedelta(days=1)
    except ValueError:
        return None
    iso = d.isocalendar()
    return f"{iso.year}-{iso.week:02d}"


def genrank_edition_url(category_key: str, week_start: str | None) -> str | None:
    code = genrank_edition_code(week_start)
    return f"{GENRANK_BASE}/ko-kr/w/{code}/c/{category_key}" if code else None


def gap_label(rank: int, cond_rank: int) -> tuple[str, str]:
    """AI 순위 → 내 조건 실제 순위 갭 문구 (gap = AI순위 − 내조건순위)."""
    gap = rank - cond_rank
    if gap > 0:
        return (f"AI {rank}위 → 내 조건 {cond_rank}위 · ▲{gap}계단", "delta-plus")
    if gap < 0:
        return (f"AI {rank}위 → 내 조건 {cond_rank}위 · ▼{-gap}계단", "delta-minus")
    return (f"AI {rank}위 = 내 조건 {cond_rank}위 · 변동 없음", "delta-zero")


def condition_ranks(results: list[dict]) -> dict:
    """slug → conditionRank. 동점이면 AI 순위가 높은 쪽을 앞에 둔다(calculator.js 와 동일)."""
    order = sorted(results, key=lambda r: (-r["net"], r["rank"]))
    return {r["slug"]: i + 1 for i, r in enumerate(order)}


def ext_link(url: str, text: str, cls: str | None = None) -> str:
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<a href="{e(url)}"{cls_attr} target="_blank" rel="noopener">{e(text)}</a>'


# ────────────────────────────── 데이터 ──────────────────────────────

class Site:
    def __init__(self) -> None:
        self.snapshot = json.loads((DATA_DIR / "genrank_snapshot.json").read_text(encoding="utf-8"))
        self.terms = json.loads((DATA_DIR / "terms_official.json").read_text(encoding="utf-8"))
        meta = self.snapshot["meta"]
        self.week = meta.get("week_start") or "2026-12-20"
        self.prev_week = meta.get("previous_week") or "2026-12-13"
        self.edition = genrank_edition_code(self.week) or ""
        self.prev_edition = genrank_edition_code(self.prev_week) or ""
        self.fetched_at = meta.get("fetched_at", "")
        self.verified_on = self.terms["meta"].get("verified_on", "2026-12-22")

        self.cards = self._enrich(self.terms["cards"], "services-financial-creditcards")
        self.banks = self._enrich(self.terms["banks"], "services-financial-banks")
        self.cite = {k: self._citation_model(k) for k in CATEGORY_KEYS}

    def _enrich(self, items: list[dict], key: str) -> list[dict]:
        rk_list = self.snapshot["categories"][key]["rankings"]["rankings"]
        by_slug = {r["slug"]: r for r in rk_list}
        out = []
        for it in items:
            row = by_slug.get(it["genrank_slug"])
            if not row:
                raise SystemExit(f"GenRank rankings에 없는 slug: {it['genrank_slug']}")
            d = dict(it)
            d["rank"] = row["rank"]
            d["score"] = row["score"]
            d["previous_rank"] = row.get("previous_rank")
            d["genrank_url"] = genrank_brand_url(it["genrank_slug"])
            d["category_url"] = genrank_category_url(key)
            d["category_key"] = key
            d["category_label"] = CATEGORY_LABEL[key]
            d["brand_path"] = f"brands/{it['slug']}/"
            if key == "services-financial-banks":
                pn = it["product_name"]
                d["full_name"] = pn if pn.startswith(it["display_name"]) else f"{it['display_name']} {pn}"
            else:
                d["full_name"] = it["display_name"]
            out.append(d)
        out.sort(key=lambda x: x["rank"])
        if [x["rank"] for x in out] != list(range(1, len(out) + 1)):
            raise SystemExit(f"{key}: top 6 terms가 GenRank 1~6위와 일치하지 않습니다: {[x['rank'] for x in out]}")
        return out

    def category(self, key: str) -> dict:
        c = self.snapshot["categories"][key]
        rk = c["rankings"]
        return {
            "key": key,
            "name_ko": rk.get("category", {}).get("name_ko") or CATEGORY_LABEL[key],
            "week_start": rk.get("week_start"),
            "previous_week": rk.get("previous_week"),
            "total": rk.get("total"),
            "rankings": rk.get("rankings", []),
            "questions": c["questions"].get("questions", []),
            "questions_total": c["questions"].get("total"),
            "citations": c["citations"],
        }

    def _citation_model(self, key: str) -> dict:
        cits = self.snapshot["categories"][key]["citations"]
        off_list = self.terms["meta"]["official_domains"]["cards" if key == "services-financial-creditcards" else "banks"]
        pub_list = self.terms["meta"]["official_domains"].get("public", [])
        rows = []
        for d in cits.get("domains", []):
            dom = d["domain"]
            if dom in off_list:
                bucket, label = "official", "공식 금융사"
            elif dom in pub_list:
                bucket, label = "public", "공공기관"
            elif dom in ("blog.naver.com", "cafe.naver.com"):
                bucket, label = "naver", "네이버 블로그·카페"
            else:
                bucket, label = "other", TYPE_KO.get(d.get("type"), "기타")
            rows.append({
                "domain": dom, "type": d.get("type"), "bucket": bucket, "bucket_label": label,
                "responses": d.get("responses", 0), "questions": d.get("questions", 0),
                "models": d.get("models", 0),
                "urls": [u for u in (d.get("urls") or []) if u.get("url")],
            })
        rows.sort(key=lambda r: (-r["responses"], -r["questions"], r["domain"]))
        total = sum(r["responses"] for r in rows)
        official = sum(r["responses"] for r in rows if r["bucket"] == "official")
        naver = sum(r["responses"] for r in rows if r["bucket"] == "naver")
        public = sum(r["responses"] for r in rows if r["bucket"] == "public")
        other = total - official - naver - public
        answers = cits.get("answers", [])
        asked = sum(a.get("asked", 0) for a in answers)
        cited = sum(a.get("cited_answers", 0) for a in answers)
        maxv = max([r["responses"] for r in rows] or [1])
        return {
            "rows": rows, "top": rows[:10], "total": total, "official": official, "naver": naver,
            "public": public, "other": other, "max": maxv, "asked": asked, "cited": cited,
            "official_domains": [r for r in rows if r["bucket"] == "official"],
            "top_domain": rows[0] if rows else None,
            "week_start": cits.get("week_start"),
            "models": len(answers),
        }


def pct(part: int, whole: int, nd: int = 1) -> str:
    if not whole:
        return "0%"
    return f"{part / whole * 100:.{nd}f}%"


def _top_benefit_line(result: dict) -> dict:
    rows = [ln for ln in result.get("lines", []) if ln.get("amount") is not None]
    return max(rows, key=lambda ln: ln["amount"]) if rows else {"label": "혜택 없음", "amount": 0}


# ────────────────────────────── 레이아웃 ──────────────────────────────

CSS_VER = "2026-12-22c"


def head(title: str, description: str, path: str, prefix: str, jsonld: list | None = None,
         og_type: str = "website") -> str:
    canonical = SITE_URL + path
    og_image = SITE_URL + "/og-image.png"
    ld = ""
    if jsonld:
        ld = "\n".join(
            f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
            for obj in jsonld
        )
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="#FAF9F6">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="{e(og_type)}">
<meta property="og:site_name" content="{e(SITE_NAME)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{e(og_image)}">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{prefix}assets/style.css?v={CSS_VER}">
{ld}
</head>"""


def site_header(prefix: str, current: str) -> str:
    home_href = prefix if prefix else "./"
    def nav(href: str, label: str, is_current: bool) -> str:
        cur = ' aria-current="page"' if is_current else ""
        return f'<a href="{href}"{cur}>{e(label)}</a>'
    return f"""<a class="skip-link" href="#main">본문으로 건너뛰기</a>
<header class="masthead">
  <div class="wrap">
    <a class="brand" href="{home_href}">AI 1위 영수증 <span class="brand-no">GENRANK 검산소</span></a>
    <nav aria-label="주요 메뉴">
      {nav(home_href, "표지", current == "home")}
      {nav(prefix + "card/", "카드 검산", current == "card")}
      {nav(prefix + "bank/", "은행 검산", current == "bank")}
      {nav(home_href + "#brands", "브랜드 12", current == "brands")}
    </nav>
  </div>
</header>"""


def site_footer(prefix: str, site: Site) -> str:
    return f"""<footer class="site-foot">
  <div class="wrap">
    <div class="foot-grid">
      <p><strong>{e(SITE_NAME)}</strong> — GenRank 개발 트랙 출품작 (c_15)</p>
      <p>데이터 기준 주 {e(site.week)} (전주 {e(site.prev_week)}) · 약관 확인일 {e(site.verified_on)}</p>
    </div>
    <p>GenRank 순위·점수·인용 데이터: {ext_link(genrank_category_url("services-financial-creditcards"), "GenRank.com 신용카드")} · {ext_link(genrank_category_url("services-financial-banks"), "GenRank.com 은행 및 뱅킹")} (측정 주 {e(site.week)}, 출처: GenRank.com). 공식 약관 수치는 각 카드사·은행 공식 상품 페이지·상품설명서에서 {e(site.verified_on)} 기준으로 확인했습니다.</p>
    <p>계산 결과는 입력한 가정에 따른 비교용 추정치입니다. 이 사이트는 금융상품의 가입·발급·투자를 권유하지 않으며, 실제 약관·혜택·금리는 각 금융사 공식 상품설명서와 약관이 우선합니다.</p>
  </div>
</footer>"""


def layout(*, site: Site, title: str, description: str, path: str, prefix: str, current: str,
           body: str, jsonld: list | None = None, og_type: str = "website") -> str:
    return (
        head(title, description, path, prefix, jsonld, og_type)
        + "\n<body>\n"
        + site_header(prefix, current)
        + '\n<main id="main">\n'
        + body
        + "\n</main>\n"
        + site_footer(prefix, site)
        + '\n</body>\n</html>\n'
    )


# ────────────────────────────── 조각들 ──────────────────────────────

def cite_chart(rows: list[dict], maxv: int) -> str:
    out = ['<div class="cite-chart" role="table" aria-label="AI 인용 출처 도메인별 응답 수">']
    for r in rows:
        w = max(2.0, round(r["responses"] / maxv * 100, 1))
        fill_cls = ""
        if r["bucket"] == "official":
            fill_cls = " cite-fill--official"
        elif r["bucket"] == "naver":
            fill_cls = " cite-fill--naver"
        urls = r.get("urls") or []
        if urls:
            top = urls[0]
            domain_html = f'<a href="{e(top["url"])}" target="_blank" rel="noopener" title="{e(top.get("title") or top["url"])}">{e(r["domain"])}</a>'
            src_html = f'<a class="cite-src" href="{e(top["url"])}" target="_blank" rel="noopener">인용 원문 →</a>'
        else:
            domain_html = e(r["domain"])
            src_html = ""
        out.append(
            '<div class="cite-row" role="row">'
            f'<div class="cite-domain" role="cell">{domain_html}<span class="cite-type">{e(r["bucket_label"])}</span>{src_html}</div>'
            f'<div class="cite-track" role="cell"><div class="cite-fill{fill_cls}" style="width:{w}%"></div></div>'
            f'<div class="cite-count" role="cell">{r["responses"]}</div>'
            '</div>'
        )
    out.append("</div>")
    return "".join(out)


def cite_urls_details(cm: dict) -> str:
    """도메인별로 AI 답변이 실제 인용한 페이지(제목·URL)를 펼쳐 보여 준다."""
    items = []
    for r in cm["rows"]:
        for u in (r.get("urls") or [])[:2]:
            items.append(
                f'<li><a href="{e(u["url"])}" target="_blank" rel="noopener">{e(u.get("title") or u["url"])}</a>'
                f'<span class="small muted"> — {e(r["domain"])} · 응답 {u.get("responses", 0)}건</span></li>'
            )
    if not items:
        return ""
    return (
        '<details class="assumptions cite-urls"><summary>AI가 실제로 인용한 페이지 제목 보기 — '
        f'도메인 {len(cm["rows"])}개 중 상위 {len(cm["top"])}개 · 페이지 {len(items)}건</summary>'
        f'<div class="body"><ul class="link-list">{"".join(items)}</ul></div></details>'
    )


# ────────────────────────── 공통: 체크리스트·액션 바·인쇄 영수증 ──────────────────────────

def checklist_html(items: list[dict], kind: str) -> str:
    groups = []
    for i, it in enumerate(items):
        lis = "".join(
            f'<li><label><input type="checkbox" data-ck="{kind}:{e(it["slug"])}:{idx}"> <span>{e(text)}</span></label></li>'
            for idx, text in enumerate(it.get("checklist", []))
        )
        hidden = "" if i == 0 else " hidden"
        label = it["display_name"] if kind == "card" else f"{it['display_name']} {it['product_name']}"
        groups.append(
            f'<div class="ck-group" data-ck-group="{e(it["slug"])}"{hidden} data-ck-label="{e(label)}">'
            f'<ul class="ck-list">{lis}</ul></div>'
        )
    return "".join(groups)


def action_bar_html(kind: str, items: list[dict]) -> str:
    """카드·은행·홈 미니 검산 결과 바로 뒤에 붙는 실행 액션 바."""
    item_kind = "bank" if kind == "bank" else "card"
    official_label = "이 조건 1위 상품 공식 안내/신청 확인 →"
    return f"""
<div class="action-bar" data-action-bar="{e(kind)}">
  <div class="paper-head"><span>결과 바로 이어서 하기</span><span>주소에 내 조건이 저장됩니다 — 즐겨찾기하면 같은 조건으로 다시 열립니다</span></div>
  <div class="action-buttons">
    <button type="button" class="btn btn--primary btn--sm" data-act="copy-link">내 조건 결과 링크 복사</button>
    <a class="btn btn--secondary btn--sm" data-out="officialLink" href="#" target="_blank" rel="noopener">{e(official_label)}</a>
    <button type="button" class="btn btn--secondary btn--sm" data-act="print">AI 1위와 내 1위 나란히 비교 영수증 인쇄/저장</button>
  </div>
  <p class="copy-msg" data-out="copyMsg" role="status" aria-live="polite"></p>
  <details class="checklist-panel" data-out="checklistPanel">
    <summary>전월실적·우대조건 체크리스트 — <span data-out="ckTitle">이 조건 1위 상품</span> <span class="ck-count" data-out="ckCount"></span></summary>
    <p class="small muted">실제로 발급·가입하기 전에 하나씩 확인하세요. 체크 상태는 이 브라우저에 저장되어 다음 방문에도 남습니다.</p>
    {checklist_html(items, item_kind)}
  </details>
</div>"""


def print_receipt_html(site: "Site", kind: str) -> str:
    titles = {"card": "카드 손익 비교 영수증", "bank": "예치금 이자 비교 영수증", "home": "통합 지갑(카드+파킹통장) 비교 영수증"}
    if kind == "home":
        rows = """
    <div class="row"><dt>카드 — AI 1위 <span data-pr="aiCardName"></span></dt><dd class="num" data-pr="aiCardNet"></dd></div>
    <div class="row row--total"><dt>카드 — 이 조건 1위 <span data-pr="bestCardName"></span></dt><dd class="num" data-pr="bestCardNet"></dd></div>
    <div class="row"><dt>파킹통장 — AI 1위 <span data-pr="aiBankName"></span></dt><dd class="num" data-pr="aiBankNet"></dd></div>
    <div class="row row--total"><dt>파킹통장 — 이 조건 1위 <span data-pr="bestBankName"></span></dt><dd class="num" data-pr="bestBankNet"></dd></div>
    <div class="row row--big"><dt>통합 지갑 합산 — AI 1위 조합</dt><dd class="num" data-pr="aiTotal"></dd></div>
    <div class="row row--total"><dt>통합 지갑 합산 — 이 조건 1위 조합</dt><dd class="num" data-pr="bestTotal"></dd></div>
    <div class="row"><dt>합산 차이 (이 조건 1위 조합 − AI 1위 조합)</dt><dd class="num" data-pr="totalDiff"></dd></div>"""
    else:
        rows = """
    <div class="row"><dt>AI 1위 (GenRank 1위) — <span data-pr="aiName"></span></dt><dd class="num" data-pr="aiNet"></dd></div>
    <div class="row row--total"><dt>이 조건 1위 — <span data-pr="bestName"></span></dt><dd class="num" data-pr="bestNet"></dd></div>
    <div class="row"><dt>차이 (이 조건 1위 − AI 1위)</dt><dd class="num" data-pr="diff"></dd></div>
    <div class="row"><dt>AI 순위 → 내 조건 순위</dt><dd data-pr="gap"></dd></div>"""
    return f"""
<section class="print-receipt" data-print-receipt aria-label="인쇄용 AI 1위 대비 비교 영수증">
  <div class="paper-head"><span>AI 1위 영수증 · {e(titles[kind])}</span><span>출처: GenRank.com · 측정 주 {e(site.week)}</span></div>
  <h2>AI 1위와 내 1위, 나란히 비교한 영수증</h2>
  <p class="pr-cond" data-pr="cond"></p>
  <dl class="ledger">{rows}
  </dl>
  <p class="small muted">데이터: GenRank.com API v2 (측정 주 {e(site.week)}, 전주 {e(site.prev_week)}) · 공식 약관 확인일 {e(site.verified_on)} · 입력한 조건으로 계산한 비교용 추정치이며 금융상품 가입·발급을 권유하지 않습니다. 실제 조건은 각 금융사 공식 약관이 우선합니다.</p>
  <p class="small muted">인쇄 시각 <span data-pr="printedAt"></span> · {e(SITE_NAME)}</p>
</section>"""


def load_error_banner() -> str:
    return """<div class="wrap narrow"><div class="state-banner" data-out="loadErr" role="alert" hidden>
  <strong>계산 데이터를 불러오지 못했습니다.</strong> <span data-out="loadErrMsg">잠시 후 다시 시도해 주세요.</span>
  <button type="button" class="btn btn--secondary btn--sm" data-act="retry">다시 시도</button>
</div></div>"""


def early_guard_script() -> str:
    return """<script>
(function () {
  if (typeof window === 'undefined') return;
  window.__c15ready = false;
  window.__c15fail = function (msg) {
    var el = document.querySelector('[data-out="loadErr"]');
    if (!el) return;
    el.hidden = false;
    var m = el.querySelector('[data-out="loadErrMsg"]');
    if (m && msg) m.textContent = msg;
  };
  window.setTimeout(function () {
    if (!window.__c15ready) window.__c15fail('계산 스크립트 응답이 지연되고 있습니다(3초 이상). 네트워크 상태를 확인하고 다시 시도해 주세요.');
  }, 3000);
  window.addEventListener('error', function (ev) {
    if (ev && ev.target && ev.target.tagName === 'SCRIPT') window.__c15fail('계산 스크립트를 불러오지 못했습니다. 다시 시도해 주세요.');
  }, true);
})();
</script>"""


JS_COMMON = r"""
  function c15Fail(msg) {
    var el = document.querySelector('[data-out="loadErr"]');
    if (!el) return;
    el.hidden = false;
    var m = el.querySelector('[data-out="loadErrMsg"]');
    if (m) m.textContent = '계산 데이터를 불러오지 못했습니다 (' + msg + '). 새로고침하거나 다시 시도해 주세요.';
  }
  function c15StorageGet() {
    try {
      if (typeof localStorage === 'undefined') return {};
      var raw = localStorage.getItem('genrank.c15.checklist.v1');
      var obj = raw ? JSON.parse(raw) : {};
      return obj && typeof obj === 'object' ? obj : {};
    } catch (e) { return {}; }
  }
  function c15StorageSet(obj) {
    try { if (typeof localStorage !== 'undefined') localStorage.setItem('genrank.c15.checklist.v1', JSON.stringify(obj)); } catch (e) {}
  }
  function c15ChecksCount() {
    var out = document.querySelector('[data-out="ckCount"]');
    if (!out) return;
    var group = null;
    Array.prototype.slice.call(document.querySelectorAll('[data-ck-group]')).forEach(function (g) { if (!g.hidden) group = g; });
    if (!group) { out.textContent = ''; return; }
    var boxes = Array.prototype.slice.call(group.querySelectorAll('[data-ck]'));
    var done = boxes.filter(function (b) { return b.checked; }).length;
    out.textContent = '· ' + done + ' / ' + boxes.length + ' 확인';
  }
  function c15ChecksApply() {
    var store = c15StorageGet();
    Array.prototype.slice.call(document.querySelectorAll('[data-ck]')).forEach(function (b) { b.checked = !!store[b.getAttribute('data-ck')]; });
    c15ChecksCount();
  }
  function c15ChecksBind() {
    Array.prototype.slice.call(document.querySelectorAll('[data-ck]')).forEach(function (b) {
      b.addEventListener('change', function () {
        var store = c15StorageGet();
        store[b.getAttribute('data-ck')] = !!b.checked;
        c15StorageSet(store);
        c15ChecksCount();
      });
    });
    c15ChecksApply();
  }
  function c15ShowGroup(slug) {
    var title = '';
    Array.prototype.slice.call(document.querySelectorAll('[data-ck-group]')).forEach(function (g) {
      var show = g.getAttribute('data-ck-group') === slug;
      g.hidden = !show;
      if (show) title = g.getAttribute('data-ck-label') || '';
    });
    var t = document.querySelector('[data-out="ckTitle"]');
    if (t) t.textContent = title || '이 조건 1위 상품';
    c15ChecksCount();
  }
  function c15CopyFallback(text) {
    try {
      if (typeof document === 'undefined' || !document.createElement || !document.body) return false;
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      var ok = document.execCommand && document.execCommand('copy');
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) { return false; }
  }
  function c15CopyText(text) {
    if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return c15CopyFallback(text); });
    }
    return c15CopyFallback(text);
  }
  function c15BindActions(getShareUrl, fillPrint) {
    var copyBtn = document.querySelector('[data-act="copy-link"]');
    if (copyBtn) copyBtn.addEventListener('click', function () {
      var url = getShareUrl();
      var msg = document.querySelector('[data-out="copyMsg"]');
      function done(ok) {
        if (msg) msg.textContent = ok ? ('복사됨 — 같은 조건으로 다시 열리는 주소: ' + url) : '복사에 실패했습니다. 주소창의 링크를 직접 복사해 주세요: ' + url;
      }
      try {
        var p = c15CopyText(url);
        if (p && typeof p.then === 'function') p.then(done); else done(!!p);
      } catch (e) { done(false); }
    });
    var printBtn = document.querySelector('[data-act="print"]');
    if (printBtn) printBtn.addEventListener('click', function () {
      if (fillPrint) fillPrint();
      if (typeof window !== 'undefined' && window.print) window.print();
    });
    Array.prototype.slice.call(document.querySelectorAll('[data-act="retry"]')).forEach(function (b) {
      b.addEventListener('click', function () { if (typeof location !== 'undefined' && location.reload) location.reload(); });
    });
  }
  function c15SetPr(name, text) {
    Array.prototype.slice.call(document.querySelectorAll('[data-pr="' + name + '"]')).forEach(function (el) { el.textContent = text; });
  }
  function c15Now() {
    try { return new Intl.DateTimeFormat('ko-KR', { dateStyle: 'long', timeStyle: 'short' }).format(new Date()); } catch (e) { return ''; }
  }
"""


def cite_key() -> str:
    return (
        '<div class="cite-key">'
        '<span><i class="k-official"></i>공식 금융사 사이트</span>'
        '<span><i class="k-naver"></i>네이버 블로그·카페</span>'
        '<span><i></i>비교 서비스·커뮤니티·언론·포털 등</span>'
        "</div>"
    )


def cite_ledger_rows(cm: dict, name: str) -> str:
    off_names = " · ".join(f'{r["domain"]}({r["responses"]})' for r in cm["official_domains"]) or "없음"
    return f"""
<dl class="ledger">
  <div class="row"><dt>AI 응답 수 (질문 {cm['asked'] // max(cm['models'], 1)}개 × 모델 {cm['models']}개)</dt><dd class="num">{cm['asked']}개</dd></div>
  <div class="row"><dt>출처를 인용한 응답</dt><dd class="num">{cm['cited']}개</dd></div>
  <div class="row"><dt>인용 응답 수 합계 (상위 {len(cm['rows'])}개 도메인)</dt><dd class="num">{cm['total']}건</dd></div>
  <div class="row row--total"><dt>공식 금융사 사이트 인용</dt><dd class="num">{cm['official']}건 · {pct(cm['official'], cm['total'])}</dd></div>
  <div class="row"><dt>네이버 블로그·카페 인용</dt><dd class="num">{cm['naver']}건 · {pct(cm['naver'], cm['total'])}</dd></div>
  <div class="row"><dt>그 외 비교 서비스·커뮤니티·언론·포털 등</dt><dd class="num">{cm['other']}건 · {pct(cm['other'], cm['total'])}</dd></div>
  <div class="row row--sub"><dt>공식 금융사 도메인</dt><dd class="num">{e(off_names)}</dd></div>
</dl>"""


def cite_sentence(cm: dict, name: str) -> str:
    top = cm["top_domain"]
    if not top:
        return f"{name}: 인용 도메인 데이터가 없습니다."
    ratio = (cm["naver"] / cm["official"]) if cm["official"] else None
    ratio_txt = f" — 블로그·카페가 {ratio:.1f}배" if ratio else ""
    return (
        f"{name}: AI 모델 {cm['models']}개가 질문에 답한 응답 {cm['asked']}개 중 {cm['cited']}개가 출처를 인용했습니다. "
        f"상위 {len(cm['rows'])}개 도메인의 인용 {cm['total']}건을 나누면 공식 금융사 사이트 {cm['official']}건({pct(cm['official'], cm['total'])}) "
        f"vs 네이버 블로그·카페 {cm['naver']}건({pct(cm['naver'], cm['total'])}){ratio_txt}입니다. "
        f"가장 많이 인용된 도메인은 {top['domain']}({top['responses']}건)입니다."
    )


# ────────────────────────────── 홈 ──────────────────────────────

MINI_SCENARIOS = [
    {
        "id": "commute", "label": "자차 출퇴근 직장인", "detail": "주유 30만·월 120만",
        "card": {"total": 1200000, "utility": 150000, "fuel": 300000, "mart": 250000, "convenience": 100000, "overseas": 150000, "mileValue": 10, "fuelPrice": 1700},
        "bank": {"principal": 10000000, "months": 12, "prefer": True},
    },
    {
        "id": "travel", "label": "해외여행·직구 준비", "detail": "해외결제 50만·월 100만",
        "card": {"total": 1000000, "utility": 80000, "fuel": 0, "mart": 150000, "convenience": 70000, "overseas": 500000, "mileValue": 10, "fuelPrice": 1700},
        "bank": {"principal": 3000000, "months": 6, "prefer": True},
    },
    {
        "id": "parking", "label": "목돈 1,000만 원 파킹 대기", "detail": "1,000만·12개월·우대 충족",
        "card": {"total": 1200000, "utility": 150000, "fuel": 300000, "mart": 250000, "convenience": 100000, "overseas": 150000, "mileValue": 10, "fuelPrice": 1700},
        "bank": {"principal": 10000000, "months": 12, "prefer": True},
    },
    {
        "id": "firstcard", "label": "사회초년생 첫 카드", "detail": "월 50만·첫 파킹 100만",
        "card": {"total": 500000, "utility": 60000, "fuel": 0, "mart": 120000, "convenience": 80000, "overseas": 40000, "mileValue": 10, "fuelPrice": 1700},
        "bank": {"principal": 1000000, "months": 12, "prefer": True},
    },
]


def _man(v) -> str:
    v = float(v)
    if v >= 10000:
        return f"{v / 10000:g}만"
    return f"{int(v):,}"


def cond_text_card(inp: dict) -> str:
    s = calc.normalize_card_input(inp)
    parts = []
    for key, label in (("utility", "공과금"), ("fuel", "주유"), ("mart", "생활/마트"), ("convenience", "편의점"), ("overseas", "해외결제")):
        if s[key] > 0:
            parts.append(f"{label} {_man(s[key])}")
    if s["other"] > 0:
        parts.append(f"기타 {_man(s['other'])}")
    detail = "·".join(parts) if parts else "항목 없음"
    return f"월 소비 {s['effectiveTotal'] / 10000:g}만원 ({detail}) · 마일 1마일 {s['mileValue']:g}원 · 유가 {s['fuelPrice']:,.0f}원/L"


def cond_text_bank(inp: dict) -> str:
    s = calc.normalize_bank_input(inp)
    return f"파킹통장 {s['principal']:,.0f}원 · {s['months']}개월{'' if s['prefer'] else ' · 우대조건 미충족'}"


def wallet_view(site: "Site", sc: dict) -> dict:
    c = calc.calc_cards(sc["card"], site.cards)
    b = calc.calc_banks(sc["bank"], site.banks)
    card_by = {x["slug"]: x for x in site.cards}
    bank_by = {x["slug"]: x for x in site.banks}
    res_c = {r["slug"]: r for r in c["results"]}
    res_b = {r["slug"]: r for r in b["results"]}
    ai_c, best_c = card_by[c["aiTopSlug"]], card_by[c["bestSlug"]]
    ai_b, best_b = bank_by[b["aiTopSlug"]], bank_by[b["bestSlug"]]
    best_cr, ai_cr = res_c[c["bestSlug"]], res_c[c["aiTopSlug"]]
    best_br, ai_br = res_b[b["bestSlug"]], res_b[b["aiTopSlug"]]
    best_c_line = _top_benefit_line({"lines": best_cr["lines"]})
    card_diff = c["bestNet"] - c["aiTopNet"]
    bank_diff = b["bestNet"] - b["aiTopNet"]
    ai_total = c["aiTopNet"] + b["aiTopNet"]
    best_total = c["bestNet"] + b["bestNet"]
    total_diff = best_total - ai_total
    if c["bestSlug"] == c["aiTopSlug"]:
        card_reason = f"카드는 AI 1위 {ai_c['display_name']}가 이 조건에서도 1위(연 {won(c['bestNet'])})입니다."
    else:
        card_reason = (
            f"카드는 이 조건 1위 {best_c['display_name']}(연 {won(c['bestNet'])})가 AI 1위 {ai_c['display_name']}({won(c['aiTopNet'])})보다 "
            f"연 {signed_won(card_diff)}입니다 — 최대 혜택 항목은 '{best_c_line['label']}' 월 {won(best_c_line['amount'])}."
        )
    if b["bestSlug"] == b["aiTopSlug"]:
        bank_reason = f"파킹통장은 AI 1위 {ai_b['display_name']} {ai_b['product_name']}가 이 조건에서도 1위(세후 {won(b['bestNet'])})입니다."
    else:
        bank_reason = (
            f"파킹통장은 이 조건 1위 {best_b['display_name']} {best_b['product_name']}(세후 {won(b['bestNet'])})가 "
            f"AI 1위 {ai_b['display_name']} {ai_b['product_name']}({won(b['aiTopNet'])})보다 연 {signed_won(bank_diff)}입니다 "
            f"(적용금리 {best_br['effRate']:.3f}% vs {ai_br['effRate']:.3f}%)."
        )
    return {
        "sc": sc,
        "cond": cond_text_card(sc["card"]) + " + " + cond_text_bank(sc["bank"]),
        "aiCardName": ai_c["display_name"], "aiCardNet": c["aiTopNet"],
        "bestCardName": best_c["display_name"], "bestCardNet": c["bestNet"], "cardDiff": card_diff,
        "aiBankName": f"{ai_b['display_name']} {ai_b['product_name']}", "aiBankNet": b["aiTopNet"],
        "bestBankName": f"{best_b['display_name']} {best_b['product_name']}", "bestBankNet": b["bestNet"], "bankDiff": bank_diff,
        "aiTotal": ai_total, "bestTotal": best_total, "totalDiff": total_diff,
        "bestCardSlug": best_c["slug"], "bestCardOfficialUrl": best_c["official_url"], "bestCardOfficialLabel": best_c["official_url_label"],
        "bestCardGap": gap_label(best_c["rank"], best_cr["conditionRank"]),
        "bestBankGap": gap_label(best_b["rank"], best_br["conditionRank"]),
        "cardQuery": "total=%d&utility=%d&fuel=%d&mart=%d&convenience=%d&overseas=%d&mileValue=%d&fuelPrice=%d" % tuple(
            int(round(sc["card"][k])) for k in ("total", "utility", "fuel", "mart", "convenience", "overseas", "mileValue", "fuelPrice")),
        "bankQuery": "principal=%d&months=%d&prefer=%d" % (int(sc["bank"]["principal"]), int(sc["bank"]["months"]), 1 if sc["bank"]["prefer"] else 0),
        "reason": card_reason + " " + bank_reason + f" 두 상품을 함께 쓰는 통합 지갑 기준으로는 AI 1위 조합 {won(ai_total)} → 이 조건 1위 조합 {won(best_total)}로 연 {signed_won(total_diff)} 차이입니다.",
        "verdict": (
            f"이 조건에서 통합 지갑(카드+파킹통장) 합산 연 순이익은 AI 1위 조합 {won(ai_total)} → 이 조건 1위 조합 {won(best_total)}로 "
            f"차이는 {signed_won(total_diff)}입니다."
        ),
    }


def render_home(site: Site) -> str:
    cc = site.category("services-financial-creditcards")
    bb = site.category("services-financial-banks")
    c_cite = site.cite["services-financial-creditcards"]
    b_cite = site.cite["services-financial-banks"]
    card_top = site.cards[0]
    bank_top = site.banks[0]
    card_change, card_change_cls = rank_change(card_top["previous_rank"], card_top["rank"])
    bank_change, bank_change_cls = rank_change(bank_top["previous_rank"], bank_top["rank"])

    d_card = calc.calc_cards(None, site.cards)
    d_bank = calc.calc_banks(None, site.banks)
    d_card_by = {r["slug"]: r for r in d_card["results"]}
    d_bank_by = {r["slug"]: r for r in d_bank["results"]}
    best_card = d_card_by.get(d_card["bestSlug"])
    best_bank = d_bank_by.get(d_bank["bestSlug"])
    best_card_item = next(x for x in site.cards if x["slug"] == d_card["bestSlug"])
    best_bank_item = next(x for x in site.banks if x["slug"] == d_bank["bestSlug"])

    # 반전 요약 문장과 근거 1줄 (기본 시나리오)
    card_in = d_card["input"]
    ai_card_res = d_card_by[d_card["aiTopSlug"]]
    best_card_line = _top_benefit_line(best_card)
    ai_card_line = _top_benefit_line(ai_card_res)
    fuel_share = (card_in["fuel"] / card_in["effectiveTotal"] * 100) if card_in["effectiveTotal"] else 0
    card_verdict = (
        f"월 120만원 소비에서 AI 1위 {card_top['display_name']}의 연 순혜택은 {won(d_card['aiTopNet'])}"
        f"이지만, 이 조건 1위 {best_card_item['display_name']}는 {won(best_card['net'])}로 차이는 {signed_won(best_card['diff'])}입니다."
    )
    if best_card_item["slug"] == "shinhan-deep-oil":
        card_reason = (
            f"왜: 월 지출의 {fuel_share:.0f}%가 주유({won(card_in['fuel'])})입니다. Deep Oil은 선택 정유사 주유 10%(월 {won(best_card_line['amount'])})가 붙지만, "
            f"Mr.Life는 공과금·TIME·주말 할인을 합쳐 월 {won(ai_card_res['monthly'])}(최대 항목 {ai_card_line['label']} {won(ai_card_line['amount'])})입니다. "
            f"단, Deep Oil은 주유비가 전월실적에서 빠져 주유 외 소비로 30만원·70만원 구간을 채워야 이 요율을 받습니다."
        )
    else:
        card_reason = (
            f"왜: 이 조건 1위 {best_card_item['display_name']}의 최대 항목은 '{best_card_line['label']}' 월 {won(best_card_line['amount'])}, "
            f"AI 1위 {card_top['display_name']}의 최대 항목은 '{ai_card_line['label']}' 월 {won(ai_card_line['amount'])}입니다."
        )
    ai_bank_res = d_bank_by[d_bank["aiTopSlug"]]
    bank_verdict = (
        f"1,000만원·12개월·우대조건 충족에서 AI 1위 {bank_top['display_name']} {bank_top['product_name']}의 세후 이자는 {won(d_bank['aiTopNet'])}"
        f"이지만, 이 조건 1위 {best_bank_item['display_name']} {best_bank_item['product_name']}는 {won(best_bank['net'])}로 차이는 {signed_won(best_bank['diff'])}입니다."
    )
    rate_gap = abs(best_bank["effRate"] - ai_bank_res["effRate"])
    bank_reason = (
        f"왜: 적용금리가 {best_bank['effRate']:.3f}%({best_bank_item['display_name']} {best_bank_item['product_name']}) vs "
        f"{ai_bank_res['effRate']:.3f}%({bank_top['display_name']} {bank_top['product_name']})로 {rate_gap:.2f}%p 차이여서, "
        f"1,000만원·12개월 세후 이자가 {won(abs(best_bank['diff']))} 달라집니다. 이자 차이는 적용금리 차이에서 나오며, 우대조건이 없는 상품은 금액 구간별 금리가 그대로 적용됩니다."
    )
    naver_ratio_cards = (c_cite["naver"] / c_cite["official"]) if c_cite["official"] else 0
    naver_ratio_banks = (b_cite["naver"] / b_cite["official"]) if b_cite["official"] else 0
    cite_contrast = (
        f"신용카드: 공식 금융사 사이트 인용 {c_cite['official']}건({pct(c_cite['official'], c_cite['total'])}) "
        f"vs 네이버 블로그·카페 {c_cite['naver']}건({pct(c_cite['naver'], c_cite['total'])}) — 블로그·카페가 {naver_ratio_cards:.1f}배. "
        f"은행·뱅킹: 공식 금융사 사이트 인용 {b_cite['official']}건({pct(b_cite['official'], b_cite['total'])}) "
        f"vs 네이버 블로그·카페 {b_cite['naver']}건({pct(b_cite['naver'], b_cite['total'])}) — 블로그·카페가 {naver_ratio_banks:.1f}배."
    )

    # 통합 지갑 (기본 시나리오)
    wallet_ai_total = d_card["aiTopNet"] + d_bank["aiTopNet"]
    wallet_best_total = d_card["bestNet"] + d_bank["bestNet"]
    wallet_diff = wallet_best_total - wallet_ai_total
    ai_card_gap, ai_card_gap_cls = gap_label(card_top["rank"], ai_card_res["conditionRank"])
    best_card_gap, best_card_gap_cls = gap_label(best_card_item["rank"], best_card["conditionRank"])
    best_bank_gap, best_bank_gap_cls = gap_label(best_bank_item["rank"], best_bank["conditionRank"])

    # ── 첫 화면 미니 검산기 (기본: 자차 출퇴근 직장인) ──
    w0 = wallet_view(site, MINI_SCENARIOS[0])
    sc_chips = "".join(
        f'<button type="button" class="chip chip--situation" data-scenario="{e(sc["id"])}" aria-pressed="{"true" if i == 0 else "false"}">'
        f'{e(sc["label"])}<span>{e(sc["detail"])}</span></button>'
        for i, sc in enumerate(MINI_SCENARIOS)
    )
    mini_calc = f"""
<div class="paper mini-calc" data-minicalc>
  <div class="paper-head"><span>지금 바로 골라 보는 내 상황 — 첫 화면 미니 검산기</span><span>상황을 누르면 카드·파킹통장 합산 순이익을 바로 계산</span></div>
  <p class="small muted">상황 칩을 누르면 아래 카드·파킹통장 합산 순이익과 이유가 즉시 바뀝니다. 조건은 주소에 남아 즐겨찾기로 다시 열 수 있습니다.</p>
  <div class="scenario-chips" role="group" aria-label="내 상황 선택">{sc_chips}</div>
  <p class="scenario-cond" data-out="scCond">{e(w0['cond'])}</p>
  <p class="verdict" data-out="scVerdict">{e(w0['verdict'])}</p>
  <dl class="ledger">
    <div class="row"><dt>카드 — AI 1위 <span data-out="scAiCardName">{e(w0['aiCardName'])}</span></dt><dd class="num"><span data-out="scAiCardNet">{won(w0['aiCardNet'])}</span></dd></div>
    <div class="row row--total"><dt>카드 — 이 조건 1위 <span data-out="scBestCardName">{e(w0['bestCardName'])}</span></dt><dd class="num"><span data-out="scBestCardNet">{won(w0['bestCardNet'])}</span> <span class="small delta-plus" data-out="scCardDiff">{signed_won(w0['cardDiff'])}</span></dd></div>
    <div class="row"><dt>파킹통장 — AI 1위 <span data-out="scAiBankName">{e(w0['aiBankName'])}</span></dt><dd class="num"><span data-out="scAiBankNet">{won(w0['aiBankNet'])}</span></dd></div>
    <div class="row row--total"><dt>파킹통장 — 이 조건 1위 <span data-out="scBestBankName">{e(w0['bestBankName'])}</span></dt><dd class="num"><span data-out="scBestBankNet">{won(w0['bestBankNet'])}</span> <span class="small delta-plus" data-out="scBankDiff">{signed_won(w0['bankDiff'])}</span></dd></div>
    <div class="row row--big"><dt>통합 지갑 합산 — AI 1위 조합</dt><dd class="num" data-out="scAiTotalNet">{won(w0['aiTotal'])}</dd></div>
    <div class="row row--total"><dt>통합 지갑 합산 — 이 조건 1위 조합</dt><dd class="num"><span data-out="scBestTotalNet">{won(w0['bestTotal'])}</span> <span class="small delta-plus" data-out="scTotalDiff">{signed_won(w0['totalDiff'])}</span></dd></div>
  </dl>
  <p class="reason" data-out="scReason">{e(w0['reason'])}</p>
  <p class="result-links"><a href="card/?{e(w0['cardQuery'])}" data-out="scCardLink">카드 검산에서 내 소비 직접 조정하기</a><a href="bank/?{e(w0['bankQuery'])}" data-out="scBankLink">은행 검산에서 예치금 직접 조정하기</a></p>
  <p class="promo-badge"><span class="tag tag--warn">종료 임박</span> 2026-12-31 종료 예정 프로모션 — 신한카드 SOL트래블 체크 해외 특화 가맹점 5%·해외 대중교통 1%. <a href="brands/shinhan-sol-travel-check/">계산 제외 안내 보기</a></p>
  <p class="revisit-line"><strong>다시 찾아올 이유:</strong> GenRank 측정 주는 <strong>매주 일요일</strong> 바뀌고 카드·은행 프로모션도 갱신됩니다. 이 검산의 조건은 주소에 남으니 즐겨찾기에 저장해 두면 다음 주에 같은 조건으로 바로 다시 대조할 수 있습니다.</p>
  {action_bar_html("home", site.cards)}
</div>"""

    # AI 인용 편향 역추적 헤드라인
    trace_block = f"""
<div class="trace-grid">
  <div class="trace-cell">
    <p class="trace-label">신용카드 · AI 응답 {c_cite['asked']}개 중 {c_cite['cited']}개가 출처 인용</p>
    <p class="trace-figure"><strong>{naver_ratio_cards:.1f}배</strong><span>네이버 블로그·카페 {pct(c_cite['naver'], c_cite['total'])} vs 공식 금융사 {pct(c_cite['official'], c_cite['total'])}</span></p>
    <p class="small muted">상위 {len(c_cite['rows'])}개 도메인 인용 {c_cite['total']}건 = 공식 금융사 {c_cite['official']}건 vs 블로그·카페 {c_cite['naver']}건. 최다 인용은 {e(c_cite['top_domain']['domain'])} {c_cite['top_domain']['responses']}건.</p>
  </div>
  <div class="trace-cell">
    <p class="trace-label">은행 및 뱅킹 · AI 응답 {b_cite['asked']}개 중 {b_cite['cited']}개가 출처 인용</p>
    <p class="trace-figure"><strong>{naver_ratio_banks:.1f}배</strong><span>네이버 블로그·카페 {pct(b_cite['naver'], b_cite['total'])} vs 공식 금융사 {pct(b_cite['official'], b_cite['total'])}</span></p>
    <p class="small muted">상위 {len(b_cite['rows'])}개 도메인 인용 {b_cite['total']}건 = 공식 금융사 {b_cite['official']}건 vs 블로그·카페 {b_cite['naver']}건. 최다 인용은 {e(b_cite['top_domain']['domain'])} {b_cite['top_domain']['responses']}건.</p>
  </div>
</div>
<p class="cite-guide"><strong>역추적 결론:</strong> AI가 1위를 고를 때 공식 금융사 안내문보다 네이버 블로그·카페 비교글을 {naver_ratio_cards:.1f}~{naver_ratio_banks:.1f}배 더 많이 읽었습니다. 그래서 AI 1위를 그대로 믿지 말고, 공식 약관 숫자로 내 소비·예치금 조건을 다시 계산해야 합니다. <a href="#citations">인용 도메인 전체 보기 →</a></p>"""

    # AI 1위 vs 공식 조건 (카드)
    card_paper = f"""
<div class="paper">
  <div class="paper-head"><span>GENRANK 신용카드 1위 · 측정 주 {e(site.week)}</span><span>출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com</a></span></div>
  <div class="paper-title">
    <h2><a href="brands/{e(card_top['slug'])}/">{e(card_top["display_name"])}</a></h2>
    <span class="rank-no">{card_top['score']:.1f}점 · <span class="{card_change_cls}">{e(card_change)}</span></span>
  </div>
  <dl class="ledger">
    <div class="row"><dt>연회비 (국내 / 해외)</dt><dd class="num">{e(card_top['annual_fee']['display'])}</dd></div>
    <div class="row"><dt>전월 실적 기준</dt><dd>{e(card_top['performance']['display'])}</dd></div>
    <div class="row"><dt>주요 혜택</dt><dd>{e(card_top['tagline'])}</dd></div>
    <div class="row"><dt>월 할인 한도</dt><dd>{e(card_top['limits_summary'])}</dd></div>
  </dl>
  <p class="result-links"><a href="brands/{e(card_top['slug'])}/">공식 약관 요약과 순위 자세히</a><a href="card/">내 소비로 검산하기</a><a href="{e(card_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com에서 {e(card_top['display_name'])} 보기</a></p>
</div>"""

    bank_paper = f"""
<div class="paper">
  <div class="paper-head"><span>GENRANK 은행·뱅킹 1위 · 측정 주 {e(site.week)}</span><span>출처: <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">GenRank.com</a></span></div>
  <div class="paper-title">
    <h2><a href="brands/{e(bank_top['slug'])}/">{e(bank_top["display_name"])} <span class="muted">{e(bank_top["product_name"])}</span></a></h2>
    <span class="rank-no">{bank_top['score']:.1f}점 · <span class="{bank_change_cls}">{e(bank_change)}</span></span>
  </div>
  <dl class="ledger">
    <div class="row"><dt>대표 상품</dt><dd>{e(bank_top['product_name'])} <span class="muted small">— {e(bank_top['product_kind'])}</span></dd></div>
    <div class="row"><dt>기본금리</dt><dd>{e(bank_top['rates']['base'])}</dd></div>
    <div class="row"><dt>우대금리</dt><dd>{e(bank_top['rates']['bonus'])}</dd></div>
    <div class="row"><dt>보관 한도</dt><dd>{e(bank_top['limit'])}</dd></div>
  </dl>
  <p class="result-links"><a href="brands/{e(bank_top['slug'])}/">금리·조건과 순위 자세히</a><a href="bank/">내 예치금으로 검산하기</a><a href="{e(bank_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com에서 {e(bank_top['display_name'])} 보기</a></p>
</div>"""

    # 기본 시나리오 검산 결과
    default_paper = f"""
<div class="paper" id="default-verdict">
  <div class="paper-head"><span>기본 시나리오 검산 결과</span><span>입력값을 바꾸면 바로 다시 계산합니다</span></div>
  <h3>카드 — 월 120만원 소비</h3>
  <p class="small muted">공과금 15만 · 주유 30만 · 생활/마트 25만 · 편의점 10만 · 해외결제 15만 · 기타 20만 · 마일 1마일 10원 · 유가 1,700원/L</p>
  <p class="verdict">{e(card_verdict)}</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 — {e(card_top['display_name'])} · 연 순혜택 <span class="small {ai_card_gap_cls}">{e(ai_card_gap)}</span></dt><dd class="num">{won(d_card['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_card_item['display_name'])} · 연 순혜택 <span class="small {best_card_gap_cls}">{e(best_card_gap)}</span></dt><dd class="num">{won(best_card['net'])} <span class="small {delta_cls(best_card['diff'])}">(AI 1위 대비 {signed_won(best_card['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(card_reason)}</p>
  <hr class="rule-dashed">
  <h3>은행 — 1,000만원 · 12개월 · 우대조건 충족</h3>
  <p class="small muted">파킹통장 세후 실수령 이자(이자소득세 15.4% 반영, 단리)</p>
  <p class="verdict">{e(bank_verdict)}</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 — {e(bank_top['display_name'])} {e(bank_top['product_name'])} · 세후 이자</dt><dd class="num">{won(d_bank['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_bank_item['display_name'])} {e(best_bank_item['product_name'])} · 세후 이자 <span class="small {best_bank_gap_cls}">{e(best_bank_gap)}</span></dt><dd class="num">{won(best_bank['net'])} <span class="small {delta_cls(best_bank['diff'])}">(AI 1위 대비 {signed_won(best_bank['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(bank_reason)}</p>
  <hr class="rule-dashed">
  <h3>통합 지갑 검산 — 카드 + 파킹통장 합산 연 순이익</h3>
  <p class="small muted">한 사람이 카드 1장과 파킹통장 1곳을 함께 쓴다고 놓은 합산 비교입니다(카드 연 순혜택 + 파킹통장 세후 이자, 결합 할인 없음).</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 조합 — {e(card_top['display_name'])} + {e(bank_top['display_name'])} {e(bank_top['product_name'])}</dt><dd class="num">{won(wallet_ai_total)}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 조합 — {e(best_card_item['display_name'])} + {e(best_bank_item['display_name'])} {e(best_bank_item['product_name'])}</dt><dd class="num">{won(wallet_best_total)} <span class="small {delta_cls(wallet_diff)}">(AI 1위 조합 대비 {signed_won(wallet_diff)})</span></dd></div>
  </dl>
  <p class="result-links"><a href="card/">내 소비로 카드 검산하기</a><a href="bank/">내 예치금으로 은행 검산하기</a></p>
</div>"""

    # AI 출처 신뢰도 영수증
    def cite_block(key: str, cm: dict, title: str, top_only: bool = True) -> str:
        rows = cm["top"] if top_only else cm["rows"]
        cat = site.category(key)
        q_links = "".join(
            f'<li><a href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">{e(q["text"])}</a> '
            f'<span class="small muted">— 질문 랭킹 점수 {(q.get("rank") or {}).get("score", 0):g}</span></li>'
            for q in sorted([q for q in cat["questions"] if q.get("status") in ("active", None)],
                            key=lambda q: -((q.get("rank") or {}).get("score") or 0))
        )
        edition = genrank_edition_url(key, site.week)
        edition_link = ext_link(edition, f"GenRank.com {CATEGORY_LABEL[key]} {site.edition} 에디션") if edition else ""
        return f"""
<div class="paper">
  <div class="paper-head"><span>{e(title)} · AI 인용 출처 영수증</span><span>측정 주 {e(site.week)} · GenRank citations API</span></div>
  <h3>AI는 어디를 읽고 1위를 골랐나</h3>
  <p class="small muted">{e(cite_sentence(cm, title))}</p>
  {cite_ledger_rows(cm, title)}
  <hr class="rule-dashed">
  {cite_chart(rows, cm['max'])}
  {cite_key()}
  <p class="small muted" style="margin-top:8px">상위 {len(rows)}개 도메인 표시(도메인은 전체 {len(cm['rows'])}개). 한 응답이 여러 도메인을 인용하면 각각 집계됩니다. 공식 금융사 사이트는 도메인 이름으로 직접 분류했습니다 — GenRank의 type 분류에서는 'other'에 속합니다. 도메인 이름을 누르면 AI가 실제로 인용한 페이지가 열립니다.</p>
  {cite_urls_details(cm)}
  <p class="result-links"><a href="{e(genrank_category_url(key))}" target="_blank" rel="noopener">GenRank.com {e(CATEGORY_LABEL[key])} 순위 페이지</a>{('<a href="' + e(edition) + '" target="_blank" rel="noopener">' + e(site.edition) + ' 에디션 고정 주소</a>') if edition else ''}</p>
  <details class="assumptions"><summary>이 카테고리에서 AI가 실제로 받은 질문 {len([q for q in cat['questions'] if q.get('status') in ('active', None)])}개 — GenRank 질문 페이지 링크</summary><div class="body"><ul class="link-list">{q_links}</ul></div></details>
</div>"""

    cite_blocks = cite_block("services-financial-creditcards", c_cite, "신용카드") + cite_block("services-financial-banks", b_cite, "은행 및 뱅킹")

    # AI가 실제로 받은 질문 섹션
    def question_rows(key: str, cm: dict, title: str) -> str:
        cat = site.category(key)
        qs = sorted([q for q in cat["questions"] if q.get("status") in ("active", None)],
                    key=lambda q: -((q.get("rank") or {}).get("score") or 0))
        lis = "".join(
            f'<li><a href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">{e(q["text"])}</a>'
            f'<span class="q-meta">GenRank 질문 랭킹 점수 {(q.get("rank") or {}).get("score", 0):g} · 측정 {q.get("weeks_measured", 0)}주 · AI {cm["models"]}곳</span></li>'
            for q in qs
        )
        return (
            f'<div class="paper"><div class="paper-head"><span>{e(title)} — AI가 실제로 던진 질문 {len(qs)}개 × AI {cm["models"]}곳 = 응답 {cm["asked"]}개</span>'
            f'<span>출처: GenRank.com questions API · 측정 주 {e(site.week)}</span></div>'
            f'<ol class="q-list">{lis}</ol>'
            f'<p class="small muted">질문을 누르면 GenRank.com의 질문별 순위 페이지로 이동합니다. 위 AI 인용 편향 역추적과 출처 영수증은 이 질문들의 답변을 모아 센 결과입니다.</p></div>'
        )

    questions_blocks = question_rows("services-financial-creditcards", c_cite, "신용카드") + question_rows("services-financial-banks", b_cite, "은행 및 뱅킹")

    # Top 6 목록
    def top_rows(items: list[dict], kind: str, res_by: dict) -> str:
        out = ['<ol class="top-list">']
        for it in items:
            change, cls = rank_change(it["previous_rank"], it["rank"])
            if kind == "card":
                sub = f"{it['kind_label']} · {it['tagline']}"
            else:
                sub = f"{it['product_name']} · {it['rates']['max']}"
            r = res_by[it["slug"]]
            gtxt, gcls = gap_label(it["rank"], r["conditionRank"])
            promo = ""
            if it.get("promo"):
                promo = f' <span class="tag tag--warn">{e(it["promo"]["until"])} 종료 예정 프로모션</span>'
            out.append(
                '<li class="top-row">'
                f'<span class="rank">{it["rank"]:02d}</span>'
                f'<span class="name"><a href="brands/{e(it["slug"])}/">{e(it["display_name"])}</a></span>'
                f'<span class="score">{it["score"]:.1f}</span>'
                f'<span class="sub">{e(sub)} · <a href="{e(it["genrank_url"])}" target="_blank" rel="noopener">GenRank.com에서 보기</a>{promo}</span>'
                f'<span class="delta {cls}">{e(change)}</span>'
                f'<span class="gap-line small {gcls}">{e(gtxt)} (기본 시나리오)</span>'
                "</li>"
            )
        out.append("</ol>")
        return "".join(out)

    # 브랜드 목록
    def brand_list(items: list[dict], kind: str) -> str:
        out = ['<ul class="brand-list">']
        for it in items:
            sub = it["kind_label"] if kind == "card" else it["product_name"]
            out.append(
                '<li><a href="brands/'
                + e(it["slug"]) + '/">'
                + f'<span class="b-rank">{it["rank"]:02d}</span>'
                + f'<span class="b-name">{e(it["display_name"])}<span class="b-kind">{e(sub)}</span></span>'
                + f'<span class="b-score">{it["score"]:.1f}</span>'
                + "</a></li>"
            )
        out.append("</ul>")
        return "".join(out)

    home_data = {
        "week": site.week,
        "verified_on": site.verified_on,
        "scenarios": MINI_SCENARIOS,
        "cards": [
            {"slug": it["slug"], "rank": it["rank"], "score": it["score"], "name": it["display_name"],
             "official_url": it["official_url"], "official_url_label": it["official_url_label"],
             "checklist": it.get("checklist", []), "calc_params": it["calc_params"]}
            for it in site.cards
        ],
        "banks": [
            {"slug": it["slug"], "rank": it["rank"], "score": it["score"], "name": it["full_name"],
             "official_url": it["official_url"], "official_url_label": it["official_url_label"],
             "checklist": it.get("checklist", []), "calc_spec": it["calc_spec"]}
            for it in site.banks
        ],
    }

    jsonld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME,
         "url": SITE_URL + "/", "inLanguage": "ko-KR",
         "description": "GenRank AI 추천 순위를 카드·은행 공식 약관 숫자로 검산하는 무료 도구"},
        {"@context": "https://schema.org", "@type": "ItemList", "name": f"GenRank 신용카드 Top 6 ({site.week})",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.cards]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": f"GenRank 은행 및 뱅킹 Top 6 ({site.week})",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.banks]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">GENRANK 측정 주 {e(site.week)} · 전주 {e(site.prev_week)} · 출처: GenRank.com</p>
    <h1>AI가 1위라고 했습니다.<br>내 지갑에서도 1위일까요?</h1>
    <p class="lede">신규 카드 발급 직전, 파킹통장 갈아타기 직전 — AI에게 물었을 때 나온 1위가 진짜 내 조건에서도 1위인지 10초 만에 검산하려는 직장인을 위해 만들었습니다. GenRank AI 1위를 카드·은행 공식 약관 숫자에 대입하고, AI가 1위를 고를 때 읽은 출처까지 역추적합니다.</p>
    <p class="meta-line">데이터: {ext_link(genrank_category_url(cc['key']), "GenRank.com 신용카드")} · {ext_link(genrank_category_url(bb['key']), "GenRank.com 은행 및 뱅킹")} (측정 주 {e(site.week)}) · 공식 약관 확인일 {e(site.verified_on)}</p>
  </div>
</section>

<section class="section mini-calc-section" id="mini-calc">
  <div class="wrap narrow">
    {mini_calc}
  </div>
</section>

<section class="section" id="citation-trace">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 인용 편향 역추적 — AI는 어디를 읽고 1위를 골랐나</h2>
      <span class="src">GenRank citations API · 측정 주 <strong>{e(site.week)}</strong> · 출처: GenRank.com</span>
    </div>
    {trace_block}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 1위 vs 공식 조건</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {card_paper}
    {bank_paper}
    {default_paper}
  </div>
</section>

<section class="section" id="questions">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI가 실제로 받은 질문 — 어떤 질문에 답한 순위인가</h2>
      <span class="src">GenRank questions API · 측정 주 <strong>{e(site.week)}</strong> · 출처: GenRank.com</span>
    </div>
    {questions_blocks}
  </div>
</section>

<section class="section" id="citations">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 출처 신뢰도 영수증</h2>
      <span class="src">GenRank citations API · 측정 주 <strong>{e(site.week)}</strong> · 출처: GenRank.com</span>
    </div>
    <p class="lede">GenRank는 AI 모델들이 질문에 답한 내용을 모아 카테고리 순위를 매기고, 그 답변이 인용한 출처를 함께 집계합니다(상위 20개 도메인, 측정 주 {e(site.week)}). AI가 어디를 읽고 1위를 고른 것인지 공식 금융사 사이트와 네이버 블로그·카페를 나눠 세었습니다.</p>
    <p class="cite-contrast">{e(cite_contrast)}</p>
    <p class="cite-guide"><strong>이 페이지에서 확인할 것:</strong> 공식 금융사 인용 비율이 낮으면 AI 순위는 블로그·카페 비교글의 영향이 큽니다. 1위라는 사실만 보고 고르지 말고, 위 '기본 시나리오 검산'과 내 소비·예치금 계산에서 공식 약관 숫자로 내 조건의 순혜택을 확인하세요.</p>
    {cite_blocks}
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>GenRank Top 6 — 신용카드</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 전체 {cc['total']}개 브랜드 · 출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {top_rows(site.cards, "card", d_card_by)}
    <div class="section-head" style="margin-top:28px">
      <h2>GenRank Top 6 — 은행 및 뱅킹</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 전체 {bb['total']}개 브랜드 · 출처: <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {top_rows(site.banks, "bank", d_bank_by)}
  </div>
</section>

<section class="section" id="brands">
  <div class="wrap">
    <div class="section-head">
      <h2>브랜드 12 — 개별 약관 페이지</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: GenRank.com</span>
    </div>
    <div class="actions-grid">
      <div><h3>신용카드</h3>{brand_list(site.cards, "card")}</div>
      <div><h3>은행 및 뱅킹</h3>{brand_list(site.banks, "bank")}</div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <details class="assumptions">
      <summary>이 서비스가 가정한 것</summary>
      <div class="body">
        <ul>
          <li>GenRank 순위·점수·인용 데이터는 측정 주 {e(site.week)}의 GenRank API v2 응답을 그대로 사용합니다. 순위는 매주 바뀝니다.</li>
          <li>카드 계산은 카테고리 지출이 해당 업종에서 100% 발생한다고 가정하고, 연회비는 해외겸용 기준입니다. 공식 약관의 '확인일'과 '한도'를 함께 표시합니다.</li>
          <li>은행 계산은 예치기간 동안 금리 변동이 없다고 가정한 단리 일할 계산이며, 이자소득세+지방소득세 15.4%를 원천징수한 세후 금액입니다. 예금자보호 한도는 금융회사별 1인당 1억원입니다.</li>
          <li>통합 지갑 합산은 카드 1장과 파킹통장 1곳을 함께 쓴다고 놓은 단순 합계이며, 결합 할인·우대는 없습니다.</li>
          <li>최종 결정 전에는 각 카드사·은행 공식 상품 페이지와 상품설명서를 확인하세요. 이 사이트는 금융상품 가입·발급을 권유하지 않습니다.</li>
        </ul>
      </div>
    </details>
  </div>
</section>

{print_receipt_html(site, "home")}
<script id="app-data" type="application/json">{json.dumps(home_data, ensure_ascii=False)}</script>
{early_guard_script()}
<script src="assets/calculator.js?v={CSS_VER}" onerror="window.__c15fail && window.__c15fail('계산 스크립트를 불러오지 못했습니다. 다시 시도해 주세요.')"></script>
<script>
(function () {{
  var fmt = new Intl.NumberFormat('ko-KR');
  function won(n) {{ return fmt.format(Math.round(n)) + '원'; }}
  function signed(n) {{ return n > 0 ? '+' + fmt.format(Math.round(n)) + '원' : (n < 0 ? '−' + fmt.format(Math.abs(Math.round(n))) + '원' : '0원'); }}
  function deltaCls(n) {{ return n > 0 ? 'delta-plus' : (n < 0 ? 'delta-minus' : 'delta-zero'); }}
  function setOut(name, text) {{
    Array.prototype.slice.call(document.querySelectorAll('[data-out="' + name + '"]')).forEach(function (el) {{ el.textContent = text; }});
  }}
  function setDelta(name, n) {{
    Array.prototype.slice.call(document.querySelectorAll('[data-out="' + name + '"]')).forEach(function (el) {{
      el.textContent = signed(n);
      el.className = 'small ' + deltaCls(n);
    }});
  }}
  {JS_COMMON}
  c15BindActions(function () {{
    if (typeof location === 'undefined') return '';
    return location.origin + location.pathname + '?scenario=' + currentId;
  }}, function () {{ fillPrint(lastView); }});

  try {{
    var data;
    try {{ data = JSON.parse(document.getElementById('app-data').textContent); }}
    catch (e) {{ c15Fail('계산 데이터(JSON)를 읽지 못했습니다'); return; }}
    if (typeof Calculator === 'undefined') {{ c15Fail('계산 엔진 스크립트를 불러오지 못했습니다'); return; }}
    var bySlug = {{}};
    data.cards.forEach(function (c) {{ bySlug[c.slug] = c; }});
    data.banks.forEach(function (b) {{ bySlug[b.slug] = b; }});
    var scenarios = data.scenarios || [];
    var currentId = scenarios.length ? scenarios[0].id : '';
    if (typeof location !== 'undefined' && location.search) {{
      var m = /[?&]scenario=([\\w-]+)/.exec(location.search);
      if (m) {{
        for (var i = 0; i < scenarios.length; i++) if (scenarios[i].id === m[1]) currentId = m[1];
      }}
    }}
    var lastView = null;
    function cardCond(inp) {{
      var parts = [];
      [['utility', '공과금'], ['fuel', '주유'], ['mart', '생활/마트'], ['convenience', '편의점'], ['overseas', '해외결제']].forEach(function (p) {{
        if (inp[p[0]] > 0) parts.push(p[1] + ' ' + (inp[p[0]] / 10000) + '만');
      }});
      if (inp.other > 0) parts.push('기타 ' + (inp.other / 10000) + '만');
      return '월 소비 ' + (inp.effectiveTotal / 10000) + '만원 (' + parts.join('·') + ') · 마일 1마일 ' + inp.mileValue + '원 · 유가 ' + fmt.format(inp.fuelPrice) + '원/L';
    }}
    function bankCond(inp) {{
      return '파킹통장 ' + fmt.format(inp.principal) + '원 · ' + inp.months + '개월' + (inp.prefer ? '' : ' · 우대조건 미충족');
    }}
    function topLine(r) {{
      var best = null;
      r.lines.forEach(function (ln) {{ if (ln.amount !== null && (!best || ln.amount > best.amount)) best = ln; }});
      return best || {{ label: '혜택 없음', amount: 0 }};
    }}
    function render() {{
      var sc = null;
      for (var i = 0; i < scenarios.length; i++) if (scenarios[i].id === currentId) sc = scenarios[i];
      if (!sc) sc = scenarios[0];
      var w = Calculator.calcWallet(sc.card, sc.bank, data.cards, data.banks);
      var c = w.card, b = w.bank;
      var aiCard = bySlug[c.aiTopSlug], bestCard = bySlug[c.bestSlug];
      var aiBank = bySlug[b.aiTopSlug], bestBank = bySlug[b.bestSlug];
      var resC = {{}}, resB = {{}};
      c.results.forEach(function (r) {{ resC[r.slug] = r; }});
      b.results.forEach(function (r) {{ resB[r.slug] = r; }});
      var bestCR = resC[c.bestSlug], aiCR = resC[c.aiTopSlug], bestBR = resB[b.bestSlug], aiBR = resB[b.aiTopSlug];
      var cond = cardCond(c.input) + ' + ' + bankCond(b.input);
      var verdict = '이 조건에서 통합 지갑(카드+파킹통장) 합산 연 순이익은 AI 1위 조합 ' + won(w.aiTotal) + ' → 이 조건 1위 조합 ' + won(w.bestTotal) + '로 차이는 ' + signed(w.diff) + '입니다.';
      var tl = topLine(bestCR);
      var cardReason = (c.bestSlug === c.aiTopSlug)
        ? ('카드는 AI 1위 ' + aiCard.name + '가 이 조건에서도 1위(연 ' + won(c.bestNet) + ')입니다.')
        : ('카드는 이 조건 1위 ' + bestCard.name + '(연 ' + won(c.bestNet) + ')가 AI 1위 ' + aiCard.name + '(' + won(c.aiTopNet) + ')보다 연 ' + signed(w.cardDiff) + '입니다 — 최대 혜택 항목은 \\'' + tl.label + '\\' 월 ' + won(tl.amount) + '.');
      var bankReason = (b.bestSlug === b.aiTopSlug)
        ? ('파킹통장은 AI 1위 ' + aiBank.name + '가 이 조건에서도 1위(세후 ' + won(b.bestNet) + ')입니다.')
        : ('파킹통장은 이 조건 1위 ' + bestBank.name + '(세후 ' + won(b.bestNet) + ')가 AI 1위 ' + aiBank.name + '(' + won(b.aiTopNet) + ')보다 연 ' + signed(w.bankDiff) + '입니다 (적용금리 ' + bestBR.effRate.toFixed(3) + '% vs ' + aiBR.effRate.toFixed(3) + '%).');
      var reason = cardReason + ' ' + bankReason + ' 두 상품을 함께 쓰는 통합 지갑 기준으로는 AI 1위 조합 ' + won(w.aiTotal) + ' → 이 조건 1위 조합 ' + won(w.bestTotal) + '로 연 ' + signed(w.diff) + ' 차이입니다.';
      setOut('scCond', cond);
      setOut('scVerdict', verdict);
      setOut('scAiCardName', aiCard.name);
      setOut('scAiCardNet', won(c.aiTopNet));
      setOut('scBestCardName', bestCard.name);
      setOut('scBestCardNet', won(c.bestNet));
      setDelta('scCardDiff', w.cardDiff);
      setOut('scAiBankName', aiBank.name);
      setOut('scAiBankNet', won(b.aiTopNet));
      setOut('scBestBankName', bestBank.name);
      setOut('scBestBankNet', won(b.bestNet));
      setDelta('scBankDiff', w.bankDiff);
      setOut('scAiTotalNet', won(w.aiTotal));
      setOut('scBestTotalNet', won(w.bestTotal));
      setDelta('scTotalDiff', w.diff);
      setOut('scReason', reason);
      setOut('scReason', reason);
      var cl = document.querySelector('[data-out="scCardLink"]');
      if (cl) cl.setAttribute('href', 'card/?' + Calculator.buildCardQuery(c.input));
      var bl = document.querySelector('[data-out="scBankLink"]');
      if (bl) bl.setAttribute('href', 'bank/?' + Calculator.buildBankQuery(b.input));
      var off = document.querySelector('[data-out="officialLink"]');
      if (off) {{ off.setAttribute('href', bestCard.official_url); off.textContent = '이 조건 1위 ' + bestCard.name + ' 공식 안내/신청 확인 →'; }}
      c15ShowGroup(bestCard.slug);
      currentId = sc.id;
      lastView = w;
      if (typeof history !== 'undefined' && history.replaceState && typeof location !== 'undefined') {{
        history.replaceState(null, '', location.pathname + '?scenario=' + sc.id);
      }}
    }}
    function fillPrint(w) {{
      if (!w) return;
      var c = w.card, b = w.bank;
      var aiCard = bySlug[c.aiTopSlug], bestCard = bySlug[c.bestSlug], aiBank = bySlug[b.aiTopSlug], bestBank = bySlug[b.bestSlug];
      c15SetPr('cond', '선택한 상황: ' + (currentId ? ({{\"commute\":\"자차 출퇴근 직장인\",\"travel\":\"해외여행·직구 준비\",\"parking\":\"목돈 1,000만 원 파킹 대기\",\"firstcard\":\"사회초년생 첫 카드\"}}[currentId] || currentId) : '') + ' · ' + cardCond(c.input) + ' + ' + bankCond(b.input));
      c15SetPr('aiCardName', aiCard.name); c15SetPr('aiCardNet', won(c.aiTopNet));
      c15SetPr('bestCardName', bestCard.name); c15SetPr('bestCardNet', won(c.bestNet));
      c15SetPr('aiBankName', aiBank.name); c15SetPr('aiBankNet', won(b.aiTopNet));
      c15SetPr('bestBankName', bestBank.name); c15SetPr('bestBankNet', won(b.bestNet));
      c15SetPr('aiTotal', won(w.aiTotal)); c15SetPr('bestTotal', won(w.bestTotal)); c15SetPr('totalDiff', signed(w.diff));
      c15SetPr('printedAt', c15Now());
    }}
    Array.prototype.slice.call(document.querySelectorAll('[data-scenario]')).forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        currentId = btn.getAttribute('data-scenario');
        Array.prototype.slice.call(document.querySelectorAll('[data-scenario]')).forEach(function (x) {{
          x.setAttribute('aria-pressed', x === btn ? 'true' : 'false');
        }});
        render();
      }});
    }});
    c15ChecksBind();
    render();
    if (typeof window !== 'undefined') window.__c15ready = true;
  }} catch (err) {{
    c15Fail(err && err.message ? err.message : '알 수 없는 오류');
  }}
}})();
</script>"""

    return layout(
        site=site,
        title=f"{SITE_NAME} — AI가 고른 1위 카드·은행, 공식 약관으로 검산",
        description=f"GenRank 측정 주 {site.week} AI 1위 신용카드({card_top['display_name']})·은행({bank_top['display_name']})을 공식 연회비·금리·한도 약관으로 검산합니다. 첫 화면 미니 검산기, AI 인용 출처(네이버 블로그 vs 공식 금융사) 역추적, 내 조건 URL 공유.",
        path="/", prefix="", current="home", body=body, jsonld=jsonld,
    )


# ────────────────────────────── 카드 계산 페이지 ──────────────────────────────

def lines_html(lines: list[dict]) -> str:
    out = ['<ul class="lines" data-field="lines">']
    for ln in lines:
        if ln.get("amount") is None:
            out.append(f'<li class="line-note">{e(ln["label"])}</li>')
        else:
            out.append(f'<li><span>{e(ln["label"])}</span><span class="amt">{won(ln["amount"])}</span></li>')
    out.append("</ul>")
    return "".join(out)


def render_card_page(site: Site) -> str:
    d = calc.calc_cards(None, site.cards)
    res_by = {r["slug"]: r for r in d["results"]}
    prefix = "../"
    best_item = next(x for x in site.cards if x["slug"] == d["bestSlug"])
    ai_item = next(x for x in site.cards if x["slug"] == d["aiTopSlug"])

    fields = [
        ("total", "월 총액", 0, 5000000, 50000, 1200000),
        ("utility", "공과금 (전기·가스·통신)", 0, 1000000, 10000, 150000),
        ("fuel", "주유", 0, 1000000, 10000, 300000),
        ("mart", "생활/마트", 0, 1500000, 10000, 250000),
        ("convenience", "편의점", 0, 500000, 5000, 100000),
        ("overseas", "해외결제", 0, 2000000, 10000, 150000),
    ]
    field_html = []
    for key, label, mn, mx, step, val in fields:
        field_html.append(
            '<div class="field">'
            f'<label for="num-{key}">{e(label)}</label>'
            f'<input type="range" data-range="{key}" min="{mn}" max="{mx}" step="{step}" value="{val}" aria-label="{e(label)} 슬라이더">'
            f'<div class="num-box"><input type="number" id="num-{key}" data-num="{key}" min="{mn}" max="{mx}" step="{step}" value="{val}" inputmode="numeric"><span class="unit">원</span></div>'
            "</div>"
        )
    fields_html = "\n".join(field_html)

    result_blocks = []
    for it in site.cards:
        r = res_by[it["slug"]]
        change, change_cls = rank_change(it["previous_rank"], it["rank"])
        is_best = it["slug"] == d["bestSlug"]
        best_hidden = "" if is_best else " hidden"
        gtxt, gcls = gap_label(it["rank"], r["conditionRank"])
        result_blocks.append(f"""
<article class="result{' is-best' if is_best else ''}" data-slug="{e(it['slug'])}">
  <header class="result-head">
    <span class="rank">{it['rank']:02d}</span>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['display_name'])}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['kind_label'])}</span></span>
  </header>
  <p class="result-meta">GenRank {it['score']:.1f}점 · <span class="{change_cls}">{e(change)}</span> · {e(it['annual_fee']['display'])} · {e(it['performance']['display'])}</p>
  <p class="gap-line small {gcls}" data-gap>{e(gtxt)}</p>
  <dl class="ledger">
    <div class="row"><dt>연 혜택 (월 혜택 × 12)</dt><dd class="num" data-field="annualBenefit">{won(r['annualBenefit'])}</dd></div>
    <div class="row"><dt>연회비 ({'해외겸용' if it['kind'] == 'credit' else '체크카드'})</dt><dd class="num" data-field="annualFee">−{won(r['annualFee'])}</dd></div>
    <div class="row row--total"><dt>연 순혜택 (연 혜택 − 연회비)</dt><dd class="num" data-field="net">{won(r['net'])}</dd></div>
    <div class="row"><dt>AI 1위 대비 차액</dt><dd class="num {delta_cls(r['diff'])}" data-field="diff">{signed_won(r['diff'])}</dd></div>
  </dl>
  {lines_html(r['lines'])}
  <p class="result-links">
    <a href="{e(it['official_url'])}" target="_blank" rel="noopener">{e(it['official_url_label'])}</a>
    <a href="{prefix}brands/{e(it['slug'])}/">약관·순위 자세히</a>
    <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener">GenRank.com에서 {e(it['display_name'])} 보기</a>
    <a href="{e(it['category_url'])}" target="_blank" rel="noopener">GenRank.com 신용카드 순위</a>
  </p>
</article>""")

    app_data = {
        "week": site.week,
        "verified_on": site.verified_on,
        "cards": [
            {
                "slug": it["slug"], "rank": it["rank"], "score": it["score"],
                "name": it["display_name"], "official_url": it["official_url"],
                "official_url_label": it["official_url_label"],
                "checklist": it.get("checklist", []), "calc_params": it["calc_params"],
            }
            for it in site.cards
        ],
    }
    jsonld = [
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "카드 손익 영수증",
         "url": SITE_URL + "/card/", "applicationCategory": "FinanceApplication",
         "operatingSystem": "Any", "inLanguage": "ko-KR",
         "description": "월 소비 항목을 입력하면 GenRank 신용카드 Top 6의 연 순혜택과 AI 1위 대비 차액을 계산"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "카드 손익 영수증", "item": SITE_URL + "/card/"},
        ]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">신용카드 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>카드 손익 영수증</h1>
    <p class="lede">월 소비 항목을 입력하면 GenRank 신용카드 Top 6(측정 주 {e(site.week)}) 각각의 예상 연 순혜택(연 혜택 − 연회비)과 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{e(ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다. 조건은 주소(URL)에 자동으로 저장됩니다.</p>
  </div>
</section>

<section class="section" style="margin-top:24px">
  <div class="wrap narrow">
    <div class="paper" id="calc">
      <div class="paper-head"><span>월 소비 입력</span><span>금액 단위: 원 · 입력 즉시 계산</span></div>
      <div class="calc-form">
{fields_html}
      </div>
      <details class="assumptions">
        <summary>계산 가정 바꾸기 — 마일리지 가치 · 유가</summary>
        <div class="body">
          <div class="field">
            <label for="num-mileValue">마일리지 1마일 가치</label>
            <input type="range" data-range="mileValue" min="5" max="30" step="1" value="10" aria-label="마일리지 1마일 가치 슬라이더">
            <div class="num-box"><input type="number" id="num-mileValue" data-num="mileValue" min="1" max="100" step="1" value="10" inputmode="numeric"><span class="unit">원</span></div>
          </div>
          <div class="field">
            <label for="num-fuelPrice">휘발유 가격 (리터당)</label>
            <input type="range" data-range="fuelPrice" min="1200" max="2500" step="50" value="1700" aria-label="휘발유 가격 슬라이더">
            <div class="num-box"><input type="number" id="num-fuelPrice" data-num="fuelPrice" min="500" max="5000" step="50" value="1700" inputmode="numeric"><span class="unit">원/L</span></div>
          </div>
          <p class="small muted" style="margin-top:10px">마일리지 가치는 대한항공 마일리지를 항공권에 쓸 때의 환산 범위(이코노미 약 7~15원, 2026년 기준)를 참고해 기본 10원으로 둡니다. 유가는 신한카드 Mr.Life '주유 리터당 60원' 할인을 금액 할인으로 환산할 때 씁니다.</p>
        </div>
      </details>
      <div class="calc-summary">
        <span>카테고리 합계 <strong class="num" data-out="sumCats">{won(d['input']['sumCats'])}</strong></span>
        <span>기타(식비·교통·온라인쇼핑 등) <strong class="num" data-out="other">{won(d['input']['other'])}</strong></span>
        <span>이 조건 1위 <strong data-out="bestName">{e(best_item['display_name'])}</strong> · 연 순혜택 <strong class="num" data-out="bestNet">{won(d['bestNet'])}</strong></span>
        <button type="button" class="chip" data-reset>기본 시나리오로</button>
      </div>
      <p class="warn-line" data-out="warn" hidden></p>
      <p class="restore-msg" data-out="restoreMsg" role="status" hidden></p>
      <div class="state-panel" data-out="empty" role="status" hidden>
        <strong>월 소비가 0원이라 혜택을 계산할 수 없습니다.</strong>
        <p>공과금·주유·생활/마트·편의점·해외결제·월 총액이 모두 0원입니다. 기본 시나리오(월 120만원)로 채워 바로 비교해 보세요.</p>
        <button type="button" class="btn btn--primary btn--sm" data-reset>기본 시나리오로 채우기</button>
      </div>
      <div class="state-panel state-panel--warn" data-out="below" role="status" hidden>
        <strong>월 소비가 30만원 미만입니다.</strong>
        <p>전월 실적 조건이 있는 카드(신한카드 Mr.Life · Deep Oil · SOL트래블 체크)는 이 조건에서 할인이 0원으로 계산됩니다. 기본 시나리오(월 120만원)로 올려 비교해 보세요.</p>
        <button type="button" class="btn btn--secondary btn--sm" data-reset>기본 시나리오로 채우기</button>
      </div>
    </div>
    {action_bar_html("card", site.cards)}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>카드 6종 — 연 순혜택 영수증</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url('services-financial-creditcards'))}" target="_blank" rel="noopener">GenRank.com</a> · 약관 확인일 {e(site.verified_on)}</span>
    </div>
{"".join(result_blocks)}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>계산 가정과 한도</h2>
      <span class="src">공식 약관 원문 링크는 각 카드 행의 '공식 카드 안내'</span>
    </div>
    <dl class="ledger">
      <div class="row"><dt>카테고리 분류</dt><dd>공과금(전기·도시가스·통신) · 주유 · 생활/마트 · 편의점 · 해외결제 · 기타(식비·교통·온라인쇼핑 등)</dd></div>
      <div class="row"><dt>전월실적</dt><dd>월 총액 기준. 카드별 실적 제외 항목은 반영(Deep Oil은 주유비 제외, SOL트래블 체크는 해외·공과금 제외)</dd></div>
      <div class="row"><dt>연회비</dt><dd>해외겸용(또는 Mastercard/Amex) 기준. 체크카드는 0원</dd></div>
      <div class="row"><dt>연 순혜택</dt><dd>월 혜택 × 12 − 연회비. 신규 발급 연회비 캐시백·프로모션은 제외</dd></div>
      <div class="row"><dt>AI 1위 대비 차액</dt><dd>이 조건에서의 연 순혜택 − GenRank 1위 카드의 연 순혜택 (음수는 AI 1위보다 적다는 뜻)</dd></div>
      <div class="row"><dt>AI 순위 → 내 조건 순위 갭</dt><dd>같은 조건에서 6종을 연 순혜택 순으로 다시 세운 순위. ▲는 AI 순위보다 올라간 계단 수, ▼는 내려간 계단 수</dd></div>
    </dl>
    <details class="assumptions">
      <summary>카드별 상세 가정 — 펼치기</summary>
      <div class="body">
        <ul>
{''.join(f"<li><strong>{e(it['display_name'])}</strong>: {e(' / '.join(it.get('calc_notes', [])) or '별도 가정 없음')}</li>" for it in site.cards)}
        </ul>
        <p class="small muted">해외 결제 이용수수료(카드별 0.18~1.6% 내외)는 트래블로그·SOL트래블 체크의 면제분만 반영하고 나머지는 계산에서 제외했습니다. 실제 청구액은 환율·매입일·브랜드 수수료에 따라 달라집니다.</p>
      </div>
    </details>
  </div>
</section>

{print_receipt_html(site, "card")}
<script id="app-data" type="application/json">{json.dumps(app_data, ensure_ascii=False)}</script>
{early_guard_script()}
<script src="{prefix}assets/calculator.js?v={CSS_VER}" onerror="window.__c15fail && window.__c15fail('계산 스크립트를 불러오지 못했습니다. 다시 시도해 주세요.')"></script>
<script>
(function () {{
  var data;
  try {{ data = JSON.parse(document.getElementById('app-data').textContent); }}
  catch (e) {{ c15FailNow('계산 데이터(JSON)를 읽지 못했습니다'); return; }}
  var fmt = new Intl.NumberFormat('ko-KR');
  function won(n) {{ return fmt.format(Math.round(n)) + '원'; }}
  function signed(n) {{ return n > 0 ? '+' + fmt.format(Math.round(n)) + '원' : (n < 0 ? '−' + fmt.format(Math.abs(Math.round(n))) + '원' : '0원'); }}
  function deltaCls(n) {{ return n > 0 ? 'delta-plus' : (n < 0 ? 'delta-minus' : 'delta-zero'); }}
  function c15FailNow(msg) {{
    var el = document.querySelector('[data-out="loadErr"]');
    if (el) {{ el.hidden = false; var m = el.querySelector('[data-out="loadErrMsg"]'); if (m) m.textContent = msg + '. 새로고침하거나 다시 시도해 주세요.'; }}
  }}
  {JS_COMMON}
  c15BindActions(function () {{
    if (typeof location === 'undefined') return '';
    return location.origin + location.pathname + '?' + Calculator.buildCardQuery(last ? last.input : {{}});
  }}, function () {{ fillPrint(last); }});
  try {{
    if (typeof Calculator === 'undefined') {{ c15Fail('계산 엔진 스크립트를 불러오지 못했습니다'); return; }}
    var bySlug = {{}};
    data.cards.forEach(function (c) {{ bySlug[c.slug] = c; }});
    var nums = Array.prototype.slice.call(document.querySelectorAll('[data-num]'));
    var ranges = Array.prototype.slice.call(document.querySelectorAll('[data-range]'));
    var last = null;
    function readInput() {{
      var v = {{}};
      nums.forEach(function (el) {{ v[el.getAttribute('data-num')] = el.value; }});
      return v;
    }}
    function sync(from) {{
      var name = from.getAttribute(from.hasAttribute('data-num') ? 'data-num' : 'data-range');
      if (from.hasAttribute('data-num')) {{
        var r = document.querySelector('[data-range="' + name + '"]');
        if (r) r.value = from.value;
      }} else {{
        var n = document.querySelector('[data-num="' + name + '"]');
        if (n) n.value = from.value;
      }}
    }}
    function gapText(r) {{
      if (r.gap > 0) return 'AI ' + r.rank + '위 → 내 조건 ' + r.conditionRank + '위 · ▲' + r.gap + '계단';
      if (r.gap < 0) return 'AI ' + r.rank + '위 → 내 조건 ' + r.conditionRank + '위 · ▼' + (-r.gap) + '계단';
      return 'AI ' + r.rank + '위 = 내 조건 ' + r.conditionRank + '위 · 변동 없음';
    }}
    function gapCls(r) {{ return r.gap > 0 ? 'delta-plus' : (r.gap < 0 ? 'delta-minus' : 'delta-zero'); }}
    function condText(inp) {{
      var parts = [];
      [['utility', '공과금'], ['fuel', '주유'], ['mart', '생활/마트'], ['convenience', '편의점'], ['overseas', '해외결제']].forEach(function (p) {{
        if (inp[p[0]] > 0) parts.push(p[1] + ' ' + (inp[p[0]] / 10000) + '만');
      }});
      if (inp.other > 0) parts.push('기타 ' + (inp.other / 10000) + '만');
      return '월 소비 ' + (inp.effectiveTotal / 10000) + '만원 (' + parts.join('·') + ') · 마일 1마일 ' + inp.mileValue + '원 · 유가 ' + fmt.format(inp.fuelPrice) + '원/L';
    }}
    function fillPrint(out) {{
      if (!out) return;
      var byR = {{}};
      out.results.forEach(function (r) {{ byR[r.slug] = r; }});
      var ai = byR[out.aiTopSlug], best = byR[out.bestSlug];
      var aiCard = bySlug[out.aiTopSlug], bestCard = bySlug[out.bestSlug];
      c15SetPr('cond', condText(out.input));
      c15SetPr('aiName', aiCard ? aiCard.name : '');
      c15SetPr('aiNet', won(ai.net));
      c15SetPr('bestName', bestCard ? bestCard.name : '');
      c15SetPr('bestNet', won(best.net));
      c15SetPr('diff', signed(best.diff));
      c15SetPr('gap', gapText(best) + ' (' + out.results.length + '개 중 ' + best.conditionRank + '위)');
      Array.prototype.slice.call(document.querySelectorAll('[data-pr="diff"]')).forEach(function (el) {{ el.className = 'num ' + deltaCls(best.diff); }});
      c15SetPr('printedAt', c15Now());
    }}
    function render() {{
      var out = Calculator.calcCards(readInput(), data.cards);
      last = out;
      document.querySelector('[data-out="sumCats"]').textContent = won(out.input.sumCats);
      document.querySelector('[data-out="other"]').textContent = won(out.input.other);
      document.querySelector('[data-out="bestNet"]').textContent = won(out.bestNet);
      var bestCard = bySlug[out.bestSlug];
      document.querySelector('[data-out="bestName"]').textContent = bestCard ? bestCard.name : '—';
      var warn = document.querySelector('[data-out="warn"]');
      if (out.input.totalAdjusted) {{
        warn.hidden = false;
        warn.textContent = '카테고리 합계(' + won(out.input.sumCats) + ')가 월 총액보다 커서 월 총액을 합계로 적용했습니다.';
      }} else {{
        warn.hidden = true;
        warn.textContent = '';
      }}
      var emptyEl = document.querySelector('[data-out="empty"]');
      if (emptyEl) emptyEl.hidden = !(out.input.effectiveTotal <= 0);
      var belowEl = document.querySelector('[data-out="below"]');
      if (belowEl) belowEl.hidden = !(out.input.effectiveTotal > 0 && out.input.effectiveTotal < 300000);
      out.results.forEach(function (r) {{
        var art = document.querySelector('.result[data-slug="' + r.slug + '"]');
        if (!art) return;
        art.querySelector('[data-field="annualBenefit"]').textContent = won(r.annualBenefit);
        art.querySelector('[data-field="annualFee"]').textContent = '−' + won(r.annualFee);
        art.querySelector('[data-field="net"]').textContent = won(r.net);
        var diffEl = art.querySelector('[data-field="diff"]');
        diffEl.textContent = signed(r.diff);
        diffEl.className = 'num ' + deltaCls(r.diff);
        var g = art.querySelector('[data-gap]');
        if (g) {{ g.textContent = gapText(r); g.className = 'gap-line small ' + gapCls(r); }}
        var best = art.querySelector('[data-best]');
        if (best) best.hidden = (r.slug !== out.bestSlug);
        art.classList.toggle('is-best', r.slug === out.bestSlug);
        var ul = art.querySelector('[data-field="lines"]');
        ul.innerHTML = '';
        r.lines.forEach(function (ln) {{
          var li = document.createElement('li');
          if (ln.amount === null) {{
            li.className = 'line-note';
            li.textContent = ln.label;
          }} else {{
            var s = document.createElement('span');
            s.textContent = ln.label;
            var a = document.createElement('span');
            a.className = 'amt';
            a.textContent = won(ln.amount);
            li.appendChild(s); li.appendChild(a);
          }}
          ul.appendChild(li);
        }});
      }});
      var offLink = document.querySelector('[data-out="officialLink"]');
      if (offLink && bestCard) {{
        offLink.setAttribute('href', bestCard.official_url);
        offLink.textContent = '이 조건 1위 ' + bestCard.name + ' 공식 안내/신청 확인 →';
      }}
      c15ShowGroup(out.bestSlug);
      fillPrint(out);
      if (typeof history !== 'undefined' && history.replaceState && typeof location !== 'undefined') {{
        history.replaceState(null, '', location.pathname + '?' + Calculator.buildCardQuery(out.input) + location.hash);
      }}
    }}
    // 주소(쿼리스트링)에 저장된 내 조건 복원
    var restored = false, invalid = [];
    if (typeof location !== 'undefined' && location.search) {{
      var q = Calculator.parseCardQuery(location.search);
      if (q.hasState) {{
        Object.keys(q.input).forEach(function (k) {{
          var n = document.querySelector('[data-num="' + k + '"]');
          var rg = document.querySelector('[data-range="' + k + '"]');
          if (n) n.value = q.input[k];
          if (rg) rg.value = q.input[k];
        }});
        restored = true;
        invalid = q.invalid || [];
      }}
    }}
    nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
    ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
    Array.prototype.slice.call(document.querySelectorAll('[data-reset]')).forEach(function (reset) {{
      reset.addEventListener('click', function () {{
        Object.keys(Calculator.DEFAULTS.card).forEach(function (k) {{
          var el = document.querySelector('[data-num="' + k + '"]');
          var rg = document.querySelector('[data-range="' + k + '"]');
          if (el) el.value = Calculator.DEFAULTS.card[k];
          if (rg) rg.value = Calculator.DEFAULTS.card[k];
        }});
        render();
      }});
    }});
    c15ChecksBind();
    render();
    if (restored) {{
      var rm = document.querySelector('[data-out="restoreMsg"]');
      if (rm) {{
        rm.hidden = false;
        rm.textContent = '주소에 저장된 내 조건을 불러왔습니다.' + (invalid.length ? ' (읽을 수 없는 값 ' + invalid.length + '개는 기본값으로 채움: ' + invalid.join(', ') + ')' : ' 아래 입력값과 숫자를 확인하세요.');
      }}
    }}
    if (typeof window !== 'undefined') window.__c15ready = true;
  }} catch (err) {{
    c15Fail(err && err.message ? err.message : '알 수 없는 오류');
  }}
}})();
</script>"""

    return layout(
        site=site, title="카드 손익 영수증 — 내 월 소비로 AI 1위 카드 검산 | AI 1위 영수증",
        description=f"월 공과금·주유·마트·편의점·해외결제를 입력하면 GenRank 신용카드 Top 6(측정 주 {site.week})의 연 순혜택(연 혜택 − 연회비)과 AI 1위 {ai_item['display_name']} 대비 차액을 실시간 계산합니다.",
        path="/card/", prefix="../", current="card", body=body, jsonld=jsonld,
    )


# ────────────────────────────── 은행 계산 페이지 ──────────────────────────────

def bank_lines_html(r: dict) -> str:
    return lines_html(r.get("lines") or [])


def bank_tier_lines(r: dict, inp: dict) -> list[dict]:
    out = []
    remaining = inp["principal"]
    days = inp["days"]
    for cap, rate in r["tiers"]:
        if remaining <= 0:
            break
        portion = remaining if cap is None else min(remaining, cap)
        amt = int(calc.floor_won(portion * (rate / 100.0) * days / 365.0))
        rangel = "초과분" if cap is None else f"{int(cap):,}원 이하"
        out.append({"label": f"연 {rate:.2f}% × {portion:,.0f}원 ({rangel} · {days}일)", "amount": amt})
        remaining -= portion
    out.append({"label": f"세전 이자 {r['preTax']:,}원 − 이자소득세 15.4% {r['tax']:,}원", "amount": None})
    return out


def applied_text(r: dict, bank: dict) -> str:
    spec = bank["calc_spec"]
    if spec.get("bonus_affects_calc"):
        if r.get("bonusApplied"):
            return f"우대조건 충족 적용 — {spec.get('bonus_condition_label', '')}"
        return "우대조건 미충족 — 기본금리 적용"
    return spec.get("bonus_condition_label", "우대조건 없음")


def render_bank_page(site: Site) -> str:
    d = calc.calc_banks(None, site.banks)
    res_by = {r["slug"]: r for r in d["results"]}
    prefix = "../"
    best_item = next(x for x in site.banks if x["slug"] == d["bestSlug"])
    ai_item = next(x for x in site.banks if x["slug"] == d["aiTopSlug"])
    days = d["input"]["days"]

    result_blocks = []
    for it in site.banks:
        r = res_by[it["slug"]]
        change, change_cls = rank_change(it["previous_rank"], it["rank"])
        is_best = it["slug"] == d["bestSlug"]
        best_hidden = "" if is_best else " hidden"
        r_with_lines = dict(r)
        r_with_lines["lines"] = bank_tier_lines(r, d["input"])
        gtxt, gcls = gap_label(it["rank"], r["conditionRank"])
        result_blocks.append(f"""
<article class="result{' is-best' if is_best else ''}" data-slug="{e(it['slug'])}">
  <header class="result-head">
    <span class="rank">{it['rank']:02d}</span>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['product_name']) if it['product_name'].startswith(it['display_name']) else e(it['display_name']) + ' <span class="muted">' + e(it['product_name']) + '</span>'}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['product_kind'])}</span></span>
  </header>
  <p class="result-meta">GenRank {it['score']:.1f}점 · <span class="{change_cls}">{e(change)}</span> · <span data-field="applied">{e(applied_text(r, it))}</span></p>
  <p class="gap-line small {gcls}" data-gap>{e(gtxt)}</p>
  <dl class="ledger">
    <div class="row"><dt>적용금리 (실효, 세전)</dt><dd class="num" data-field="effRate">{r['effRate']:.3f}%</dd></div>
    <div class="row"><dt>세전 이자 ({days}일)</dt><dd class="num" data-field="preTax">{won(r['preTax'])}</dd></div>
    <div class="row"><dt>이자소득세 15.4%</dt><dd class="num" data-field="tax">−{won(r['tax'])}</dd></div>
    <div class="row row--total"><dt>세후 실수령 이자</dt><dd class="num" data-field="net">{won(r['net'])}</dd></div>
    <div class="row"><dt>AI 1위 대비 차액</dt><dd class="num {delta_cls(r['diff'])}" data-field="diff">{signed_won(r['diff'])}</dd></div>
  </dl>
  {bank_lines_html(r_with_lines)}
  <p class="result-links">
    <a href="{e(it['official_url'])}" target="_blank" rel="noopener">{e(it['official_url_label'])}</a>
    <a href="{prefix}brands/{e(it['slug'])}/">금리·조건 자세히</a>
    <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener">GenRank.com에서 {e(it['display_name'])} 보기</a>
    <a href="{e(it['category_url'])}" target="_blank" rel="noopener">GenRank.com 은행 및 뱅킹 순위</a>
  </p>
</article>""")

    app_data = {
        "week": site.week,
        "verified_on": site.verified_on,
        "banks": [
            {
                "slug": it["slug"], "rank": it["rank"], "score": it["score"],
                "name": it["full_name"], "official_url": it["official_url"],
                "official_url_label": it["official_url_label"],
                "checklist": it.get("checklist", []), "calc_spec": it["calc_spec"],
            }
            for it in site.banks
        ],
    }
    jsonld = [
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "예치금 이자 영수증",
         "url": SITE_URL + "/bank/", "applicationCategory": "FinanceApplication",
         "operatingSystem": "Any", "inLanguage": "ko-KR",
         "description": "예치금·기간·우대조건을 입력하면 GenRank 은행 Top 6 파킹통장의 세후 실수령 이자와 AI 1위 대비 차액을 계산"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "예치금 이자 영수증", "item": SITE_URL + "/bank/"},
        ]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">은행 및 뱅킹 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>예치금 이자 영수증</h1>
    <p class="lede">예치금·예치기간·우대조건 충족 여부를 입력하면 GenRank 은행·뱅킹 Top 6(측정 주 {e(site.week)})의 대표 파킹통장 세후 실수령 이자(이자소득세 15.4% 반영)와 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{e(ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다. 조건은 주소(URL)에 자동으로 저장됩니다.</p>
  </div>
</section>

<section class="section" style="margin-top:24px">
  <div class="wrap narrow">
    <div class="paper" id="calc">
      <div class="paper-head"><span>예치 조건 입력</span><span>이자소득세 15.4% 반영 · 단리 일할</span></div>
      <div class="field">
        <label for="num-principal">예치금</label>
        <input type="range" data-range="principal" min="0" max="200000000" step="1000000" value="10000000" aria-label="예치금 슬라이더">
        <div class="num-box"><input type="number" id="num-principal" data-num="principal" min="0" max="5000000000" step="1000000" value="10000000" inputmode="numeric"><span class="unit">원</span></div>
      </div>
      <div class="preset-row" role="group" aria-label="예치금 빠른 선택">
        <button type="button" class="chip" data-principal="1000000">100만원</button>
        <button type="button" class="chip" data-principal="2000000">200만원</button>
        <button type="button" class="chip" data-principal="5000000">500만원</button>
        <button type="button" class="chip" data-principal="10000000">1,000만원</button>
        <button type="button" class="chip" data-principal="50000000">5,000만원</button>
        <button type="button" class="chip" data-principal="100000000">1억원</button>
      </div>
      <div class="field">
        <label for="num-months">예치기간</label>
        <input type="range" data-range="months" min="1" max="60" step="1" value="12" aria-label="예치기간 슬라이더">
        <div class="num-box"><input type="number" id="num-months" data-num="months" min="1" max="120" step="1" value="12" inputmode="numeric"><span class="unit">개월</span></div>
      </div>
      <div class="toggle-line">
        <label><input type="checkbox" id="chk-prefer" checked> 우대조건 충족</label>
        <span class="small muted">체크 해제하면 각 은행 기본금리로 계산합니다. (우대조건이 없는 상품은 체크와 무관하게 같음)</span>
      </div>
      <div class="calc-summary">
        <span>예치기간 <strong class="num" data-out="days">{days}일</strong> (개월 × 365 ÷ 12)</span>
        <span>이 조건 1위 <strong data-out="bestName">{e(best_item['full_name'])}</strong> · 세후 이자 <strong class="num" data-out="bestNet">{won(d['bestNet'])}</strong></span>
        <button type="button" class="chip" data-reset>기본 조건으로</button>
      </div>
      <p class="restore-msg" data-out="restoreMsg" role="status" hidden></p>
      <div class="state-panel" data-out="empty" role="status" hidden>
        <strong>예치금이 0원이라 이자를 계산할 수 없습니다.</strong>
        <p>기본 조건(1,000만원·12개월·우대조건 충족)으로 채워 비교해 보세요.</p>
        <button type="button" class="btn btn--primary btn--sm" data-reset>기본 조건으로 채우기</button>
      </div>
      <div class="state-panel state-panel--warn" data-out="protect" role="status" hidden>
        <strong>예치금이 1억원을 넘습니다.</strong>
        <p>예금자보호는 금융회사별 1인당 원금+이자 1억원까지입니다. 초과분은 보호되지 않으니 보호 한도 안에서 나눠 두는 것을 검토하세요.</p>
      </div>
    </div>
    {action_bar_html("bank", site.banks)}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>은행 6종 — 세후 실수령 이자 영수증</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url('services-financial-banks'))}" target="_blank" rel="noopener">GenRank.com</a> · 금리 확인일 {e(site.verified_on)}</span>
    </div>
{"".join(result_blocks)}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>계산 가정과 한도</h2>
      <span class="src">공식 금리 원문 링크는 각 은행 행의 '공식 상품 안내'</span>
    </div>
    <dl class="ledger">
      <div class="row"><dt>이자 계산</dt><dd>예치기간 일수 = 개월 × 365 ÷ 12 (반올림) · 단리 일할 · 금리 변동 없음 가정</dd></div>
      <div class="row"><dt>세금</dt><dd>이자소득세 14% + 지방소득세 1.4% = 15.4% 원천징수 후 세후 실수령액</dd></div>
      <div class="row"><dt>우대조건 충족</dt><dd>각 은행 상품의 우대금리가 붙는 한도(200만원·300만원 등)까지만 우대금리를 적용하고 초과분은 기본금리</dd></div>
      <div class="row"><dt>AI 1위 대비 차액</dt><dd>이 조건에서의 세후 이자 − GenRank 1위 은행의 세후 이자 (음수는 AI 1위보다 적다는 뜻)</dd></div>
      <div class="row"><dt>AI 순위 → 내 조건 순위 갭</dt><dd>같은 조건에서 6종을 세후 이자 순으로 다시 세운 순위. ▲는 AI 순위보다 올라간 계단 수, ▼는 내려간 계단 수</dd></div>
      <div class="row"><dt>예금자보호</dt><dd>금융회사별 1인당 원금+이자 1억원까지(본인 명의 다른 보호상품 합산)</dd></div>
    </dl>
    <details class="assumptions">
      <summary>은행별 상세 가정 — 펼치기</summary>
      <div class="body">
        <ul>
{''.join(f"<li><strong>{e(it['display_name'])} {e(it['product_name'])}</strong>: {e(' / '.join(it.get('notes', [])) or '별도 가정 없음')}</li>" for it in site.banks)}
        </ul>
        <p class="small muted">금리는 변동금리이며 이벤트·금리쿠폰은 계산에서 제외했습니다. 가입 전 각 은행 앱의 당일 고시 금리를 확인하세요.</p>
      </div>
    </details>
  </div>
</section>

{print_receipt_html(site, "bank")}
<script id="app-data" type="application/json">{json.dumps(app_data, ensure_ascii=False)}</script>
{early_guard_script()}
<script src="{prefix}assets/calculator.js?v={CSS_VER}" onerror="window.__c15fail && window.__c15fail('계산 스크립트를 불러오지 못했습니다. 다시 시도해 주세요.')"></script>
<script>
(function () {{
  var data;
  try {{ data = JSON.parse(document.getElementById('app-data').textContent); }}
  catch (e) {{ c15FailNow('계산 데이터(JSON)를 읽지 못했습니다'); return; }}
  var fmt = new Intl.NumberFormat('ko-KR');
  function won(n) {{ return fmt.format(Math.round(n)) + '원'; }}
  function signed(n) {{ return n > 0 ? '+' + fmt.format(Math.round(n)) + '원' : (n < 0 ? '−' + fmt.format(Math.abs(Math.round(n))) + '원' : '0원'); }}
  function deltaCls(n) {{ return n > 0 ? 'delta-plus' : (n < 0 ? 'delta-minus' : 'delta-zero'); }}
  function c15FailNow(msg) {{
    var el = document.querySelector('[data-out="loadErr"]');
    if (el) {{ el.hidden = false; var m = el.querySelector('[data-out="loadErrMsg"]'); if (m) m.textContent = msg + '. 새로고침하거나 다시 시도해 주세요.'; }}
  }}
  {JS_COMMON}
  c15BindActions(function () {{
    if (typeof location === 'undefined') return '';
    return location.origin + location.pathname + '?' + Calculator.buildBankQuery(last ? last.input : {{}});
  }}, function () {{ fillPrint(last); }});
  try {{
    if (typeof Calculator === 'undefined') {{ c15Fail('계산 엔진 스크립트를 불러오지 못했습니다'); return; }}
    var bySlug = {{}};
    data.banks.forEach(function (b) {{ bySlug[b.slug] = b; }});
    var nums = Array.prototype.slice.call(document.querySelectorAll('[data-num]'));
    var ranges = Array.prototype.slice.call(document.querySelectorAll('[data-range]'));
    var preferEl = document.getElementById('chk-prefer');
    var last = null;
    function readInput() {{
      var v = {{ prefer: preferEl ? preferEl.checked : true }};
      nums.forEach(function (el) {{ v[el.getAttribute('data-num')] = el.value; }});
      return v;
    }}
    function sync(from) {{
      var name = from.getAttribute(from.hasAttribute('data-num') ? 'data-num' : 'data-range');
      if (from.hasAttribute('data-num')) {{
        var r = document.querySelector('[data-range="' + name + '"]');
        if (r) r.value = from.value;
      }} else {{
        var n = document.querySelector('[data-num="' + name + '"]');
        if (n) n.value = from.value;
      }}
    }}
    function gapText(r) {{
      if (r.gap > 0) return 'AI ' + r.rank + '위 → 내 조건 ' + r.conditionRank + '위 · ▲' + r.gap + '계단';
      if (r.gap < 0) return 'AI ' + r.rank + '위 → 내 조건 ' + r.conditionRank + '위 · ▼' + (-r.gap) + '계단';
      return 'AI ' + r.rank + '위 = 내 조건 ' + r.conditionRank + '위 · 변동 없음';
    }}
    function gapCls(r) {{ return r.gap > 0 ? 'delta-plus' : (r.gap < 0 ? 'delta-minus' : 'delta-zero'); }}
    function condText(inp) {{
      return '파킹통장 ' + fmt.format(inp.principal) + '원 · ' + inp.months + '개월' + (inp.prefer ? '' : ' · 우대조건 미충족');
    }}
    function bankLines(r, inp) {{
      var out = [];
      var remaining = inp.principal;
      var days = inp.days;
      r.tiers.forEach(function (t) {{
        if (remaining <= 0) return;
        var portion = t[0] === null ? remaining : Math.min(remaining, t[0]);
        var amt = Math.floor(portion * (t[1] / 100) * days / 365 + 1e-7);
        var rangeLabel = t[0] === null ? '초과분' : fmt.format(t[0]) + '원 이하';
        out.push({{ label: '연 ' + t[1].toFixed(2) + '% × ' + fmt.format(portion) + '원 (' + rangeLabel + ' · ' + days + '일)', amount: amt }});
        remaining -= portion;
      }});
      out.push({{ label: '세전 이자 ' + fmt.format(r.preTax) + '원 − 이자소득세 15.4% ' + fmt.format(r.tax) + '원', amount: null }});
      return out;
    }}
    function fillPrint(out) {{
      if (!out) return;
      var byR = {{}};
      out.results.forEach(function (r) {{ byR[r.slug] = r; }});
      var ai = byR[out.aiTopSlug], best = byR[out.bestSlug];
      var aiBank = bySlug[out.aiTopSlug], bestBank = bySlug[out.bestSlug];
      c15SetPr('cond', condText(out.input));
      c15SetPr('aiName', aiBank ? aiBank.name : '');
      c15SetPr('aiNet', won(ai.net));
      c15SetPr('bestName', bestBank ? bestBank.name : '');
      c15SetPr('bestNet', won(best.net));
      c15SetPr('diff', signed(best.diff));
      c15SetPr('gap', gapText(best) + ' (' + out.results.length + '개 중 ' + best.conditionRank + '위)');
      Array.prototype.slice.call(document.querySelectorAll('[data-pr="diff"]')).forEach(function (el) {{ el.className = 'num ' + deltaCls(best.diff); }});
      c15SetPr('printedAt', c15Now());
    }}
    function render() {{
      var out = Calculator.calcBanks(readInput(), data.banks);
      last = out;
      document.querySelector('[data-out="days"]').textContent = out.input.days + '일';
      document.querySelector('[data-out="bestNet"]').textContent = won(out.bestNet);
      var bestBank = bySlug[out.bestSlug];
      document.querySelector('[data-out="bestName"]').textContent = bestBank ? bestBank.name : '—';
      var emptyEl = document.querySelector('[data-out="empty"]');
      if (emptyEl) emptyEl.hidden = !(out.input.principal <= 0);
      var protectEl = document.querySelector('[data-out="protect"]');
      if (protectEl) protectEl.hidden = !(out.input.principal > 100000000);
      out.results.forEach(function (r) {{
        var art = document.querySelector('.result[data-slug="' + r.slug + '"]');
        if (!art) return;
        var bank = bySlug[r.slug];
        art.querySelector('[data-field="effRate"]').textContent = r.effRate.toFixed(3) + '%';
        art.querySelector('[data-field="preTax"]').textContent = won(r.preTax);
        art.querySelector('[data-field="tax"]').textContent = '−' + won(r.tax);
        art.querySelector('[data-field="net"]').textContent = won(r.net);
        var diffEl = art.querySelector('[data-field="diff"]');
        diffEl.textContent = signed(r.diff);
        diffEl.className = 'num ' + deltaCls(r.diff);
        var g = art.querySelector('[data-gap]');
        if (g) {{ g.textContent = gapText(r); g.className = 'gap-line small ' + gapCls(r); }}
        var applied = art.querySelector('[data-field="applied"]');
        var spec = bank.calc_spec;
        if (applied) {{
          if (spec.bonus_affects_calc) {{
            applied.textContent = r.bonusApplied ? ('우대조건 충족 적용 — ' + spec.bonus_condition_label) : '우대조건 미충족 — 기본금리 적용';
          }} else {{
            applied.textContent = spec.bonus_condition_label;
          }}
        }}
        var bestTag = art.querySelector('[data-best]');
        if (bestTag) bestTag.hidden = (r.slug !== out.bestSlug);
        art.classList.toggle('is-best', r.slug === out.bestSlug);
        var ul = art.querySelector('[data-field="lines"]');
        ul.innerHTML = '';
        bankLines(r, out.input).forEach(function (ln) {{
          var li = document.createElement('li');
          if (ln.amount === null) {{
            li.className = 'line-note';
            li.textContent = ln.label;
          }} else {{
            var s = document.createElement('span');
            s.textContent = ln.label;
            var a = document.createElement('span');
            a.className = 'amt';
            a.textContent = won(ln.amount);
            li.appendChild(s); li.appendChild(a);
          }}
          ul.appendChild(li);
        }});
      }});
      var offLink = document.querySelector('[data-out="officialLink"]');
      if (offLink && bestBank) {{
        offLink.setAttribute('href', bestBank.official_url);
        offLink.textContent = '이 조건 1위 ' + bestBank.name + ' 공식 안내/신청 확인 →';
      }}
      c15ShowGroup(out.bestSlug);
      fillPrint(out);
      if (typeof history !== 'undefined' && history.replaceState && typeof location !== 'undefined') {{
        history.replaceState(null, '', location.pathname + '?' + Calculator.buildBankQuery(out.input) + location.hash);
      }}
    }}
    // 주소(쿼리스트링)에 저장된 내 조건 복원
    var restored = false, invalid = [];
    if (typeof location !== 'undefined' && location.search) {{
      var q = Calculator.parseBankQuery(location.search);
      if (q.hasState) {{
        Object.keys(q.input).forEach(function (k) {{
          if (k === 'prefer') {{ if (preferEl) preferEl.checked = !!q.input[k]; return; }}
          var n = document.querySelector('[data-num="' + k + '"]');
          var rg = document.querySelector('[data-range="' + k + '"]');
          if (n) n.value = q.input[k];
          if (rg) rg.value = q.input[k];
        }});
        restored = true;
        invalid = q.invalid || [];
      }}
    }}
    nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
    ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
    if (preferEl) preferEl.addEventListener('change', render);
    Array.prototype.slice.call(document.querySelectorAll('[data-principal]')).forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        var v = btn.getAttribute('data-principal');
        var n = document.querySelector('[data-num="principal"]');
        var r = document.querySelector('[data-range="principal"]');
        if (n) n.value = v;
        if (r) r.value = v;
        render();
      }});
    }});
    Array.prototype.slice.call(document.querySelectorAll('[data-reset]')).forEach(function (reset) {{
      reset.addEventListener('click', function () {{
        var dd = Calculator.DEFAULTS.bank;
        document.querySelector('[data-num="principal"]').value = dd.principal;
        document.querySelector('[data-range="principal"]').value = dd.principal;
        document.querySelector('[data-num="months"]').value = dd.months;
        document.querySelector('[data-range="months"]').value = dd.months;
        if (preferEl) preferEl.checked = dd.prefer;
        render();
      }});
    }});
    c15ChecksBind();
    render();
    if (restored) {{
      var rm = document.querySelector('[data-out="restoreMsg"]');
      if (rm) {{
        rm.hidden = false;
        rm.textContent = '주소에 저장된 내 조건을 불러왔습니다.' + (invalid.length ? ' (읽을 수 없는 값 ' + invalid.length + '개는 기본값으로 채움: ' + invalid.join(', ') + ')' : ' 아래 입력값과 숫자를 확인하세요.');
      }}
    }}
    if (typeof window !== 'undefined') window.__c15ready = true;
  }} catch (err) {{
    c15Fail(err && err.message ? err.message : '알 수 없는 오류');
  }}
}})();
</script>"""

    return layout(
        site=site, title="예치금 이자 영수증 — 내 예치금으로 AI 1위 파킹통장 검산 | AI 1위 영수증",
        description=f"예치금·기간·우대조건을 입력하면 GenRank 은행·뱅킹 Top 6(측정 주 {site.week}) 파킹통장의 세후 실수령 이자(15.4% 세금 반영)와 AI 1위 {ai_item['display_name']} 대비 차액을 실시간 계산합니다.",
        path="/bank/", prefix="../", current="bank", body=body, jsonld=jsonld,
    )


# ────────────────────────────── 브랜드 페이지 ──────────────────────────────

def render_brand_page(site: Site, item: dict, kind: str) -> str:
    prefix = "../../"
    key = item["category_key"]
    change, change_cls = rank_change(item["previous_rank"], item["rank"])
    cm = site.cite[key]
    cat = site.category(key)
    default_view = calc.calc_cards(None, site.cards) if kind == "card" else calc.calc_banks(None, site.banks)
    dv_res = {r["slug"]: r for r in default_view["results"]}
    dv = dv_res[item["slug"]]
    dv_gap_txt, dv_gap_cls = gap_label(item["rank"], dv["conditionRank"])
    dv_cond = "월 120만원 소비" if kind == "card" else "1,000만원·12개월·우대 충족"
    name = item["display_name"] if kind == "card" else item["full_name"]
    calc_href = prefix + ("card/" if kind == "card" else "bank/")
    top_questions = sorted(
        [q for q in cat["questions"] if q.get("status") == "active" or q.get("status") is None],
        key=lambda q: -((q.get("rank") or {}).get("score") or 0),
    )[:4]

    if kind == "card":
        lead = item["tagline"]
        stats = [
            ("순위", f"{item['rank']}위"),
            ("점수", f"{item['score']:.1f}"),
            ("전주", f"{item['previous_rank']}위" if item["previous_rank"] is not None else "—"),
            ("분류", item["kind_label"]),
        ]
        kv_rows = [
            ("연회비", e(item["annual_fee"]["display"]) + (f'<br><span class="small muted">{e(item["annual_fee"]["note"])}</span>' if item.get("annual_fee", {}).get("note") else "")),
            ("전월 실적 기준", e(item["performance"]["display"]) + (f'<br><span class="small muted">{e(item["performance"]["note"])}</span>' if item["performance"].get("note") else "")),
            ("한도 요약", e(item["limits_summary"])),
            ("공식 상품 페이지", ext_link(item["official_url"], item["official_url_label"])),
        ]
        benefits = '<ul class="benefits">' + "".join(
            f'<li><h4>{e(b["name"])}</h4><p>{e(b["detail"])}</p><p class="limit">한도 · {e(b["limit"])}</p></li>'
            for b in item.get("benefit_rows", [])
        ) + "</ul>"
        extra = ""
        if item.get("brand_note"):
            extra = f'<p class="callout">{e(item["brand_note"])}</p>'
        if item.get("exclusions"):
            extra += f'<p class="small muted"><strong>적립·할인 제외:</strong> {e(item["exclusions"])}</p>'
        calc_panel = f"""
<p class="lede" style="font-size:16px">이 카드가 내 월 소비에서 연 순혜택이 얼마인지 계산해 보세요. GenRank Top 6과 나란히 비교하고 AI 1위와의 차액을 보여줍니다.</p>
<p><a href="{calc_href}">→ 카드 손익 영수증에서 이 카드 계산하기</a></p>"""
        method_notes = item.get("calc_notes", [])
    else:
        lead = f"{item['product_kind']} · {item['rates']['max']}"
        stats = [
            ("순위", f"{item['rank']}위"),
            ("점수", f"{item['score']:.1f}"),
            ("전주", f"{item['previous_rank']}위" if item["previous_rank"] is not None else "—"),
            ("상품", item["product_name"]),
        ]
        kv_rows = [
            ("대표 상품", e(item["product_name"]) + f' <span class="muted small">— {e(item["product_kind"])}</span>'),
            ("기본금리", e(item["rates"]["base"])),
            ("우대금리", e(item["rates"]["bonus"])),
            ("최고금리", e(item["rates"]["max"])),
            ("한도", e(item["limit"])),
            ("우대조건", e(item["conditions"])),
            ("이자 지급", e(item["payout_cycle"])),
            ("세금", e(item["tax"])),
            ("공식 안내 페이지", ext_link(item["official_url"], item["official_url_label"])),
        ]
        benefits = ""
        extra = ""
        calc_panel = f"""
<p class="lede" style="font-size:16px">이 통장에 예치금을 넣었을 때 세후 실수령 이자가 얼마인지 계산해 보세요. GenRank Top 6과 나란히 비교하고 AI 1위와의 차액을 보여줍니다.</p>
<p><a href="{calc_href}">→ 예치금 이자 영수증에서 이 상품 계산하기</a></p>"""
        method_notes = item.get("notes", [])

    unverified_html = ""
    if item.get("unverified"):
        unverified_html = '<div class="callout callout--warn"><strong>확인하지 못했거나 출처가 엇갈리는 항목</strong><ul>' + "".join(
            f"<li>{e(u)}</li>" for u in item["unverified"]
        ) + "</ul></div>"

    caution_html = ""
    if item.get("caution"):
        caution_html = (
            '<div class="callout callout--watch"><strong>AI 추천 1위와 비교할 때 놓치기 쉬운 주의점</strong>'
            f'<p>{e(item["caution"])}</p></div>'
        )
    settings_html = ""
    if item.get("settings_note"):
        settings_html = (
            '<div class="callout callout--watch"><strong>해외결제 설정 한 줄 정리</strong>'
            f'<p>{e(item["settings_note"])}</p></div>'
        )

    sources_html = '<ul class="link-list">' + "".join(
        f'<li><span class="lbl">{"공식 출처" if s.get("kind") == "official" else "참고 출처"}</span><a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["label"])}</a></li>'
        for s in item.get("sources", [])
    ) + "</ul>"

    questions_html = '<ul class="link-list">' + "".join(
        f'<li><span class="lbl">GenRank 질문 점수 {(q.get("rank") or {}).get("score", 0):g} · {e((q.get("intent") or "일반"))}</span>'
        f'<a href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">{e(q["text"])}</a></li>'
        for q in top_questions
    ) + "</ul>"

    others = [x for x in (site.cards if kind == "card" else site.banks) if x["slug"] != item["slug"]]
    others_html = '<ul class="link-list">' + "".join(
        f'<li><a href="{prefix}brands/{e(o["slug"])}/">{o["rank"]:02d}. {e(o["full_name"])}</a> <span class="small muted">· {o["score"]:.1f}점</span></li>'
        for o in others
    ) + "</ul>"

    jsonld = [
        {"@context": "https://schema.org",
         "@type": "Product" if kind == "card" else "FinancialProduct",
         "name": name,
         "brand": {"@type": "Brand", "name": item["issuer"] if kind == "card" else item["display_name"]},
         "description": (item["tagline"] if kind == "card" else f"{item['product_kind']} — 기본 {item['rates']['base']}, 최고 {item['rates']['max']}"),
         "url": SITE_URL + f"/brands/{item['slug']}/"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": item["category_label"], "item": genrank_category_url(key)},
            {"@type": "ListItem", "position": 3, "name": name, "item": SITE_URL + f"/brands/{item['slug']}/"},
        ]},
    ]

    if kind == "card":
        title = f"{item['display_name']} — 연회비·전월실적·혜택 약관 요약 | GenRank 신용카드 {item['rank']}위"
        af = item["annual_fee"]
        thr = item["performance"]["threshold"]
        perf_short = f"전월 {thr // 10000}만원 이상" if thr else "전월실적 없음"
        description = (
            f"{name} — GenRank 신용카드 {item['rank']}위({item['score']:.1f}점, 측정 주 {site.week}). "
            f"연회비 국내 {af['domestic']:,}원·해외 {af['overseas']:,}원, {perf_short}. {item['tagline']}. "
            f"공식 약관 확인일 {site.verified_on}."
        )
    else:
        title = f"{item['display_name']} {item['product_name']} — 금리·한도·우대조건 요약 | GenRank 은행·뱅킹 {item['rank']}위"

        def _rate_short(tiers: list) -> str:
            parts = []
            for cap, rate in tiers:
                if cap is None:
                    parts.append(f"{rate:.2f}%" if not parts else f"초과 {rate:.2f}%")
                else:
                    cap_txt = f"{cap / 100000000:g}억원 이하" if cap >= 100000000 else f"{cap // 10000:,}만원 이하"
                    parts.append(f"{cap_txt} {rate:.2f}%")
            return " / ".join(parts)

        spec = item["calc_spec"]
        rates_short = _rate_short(spec["best_tiers"] if spec.get("bonus_affects_calc") else spec["base_tiers"])
        bonus_txt = "우대조건 충족 시 " if spec.get("bonus_affects_calc") else ""
        limit_short = f"우대금리 한도 {spec['best_tiers'][0][0] // 10000:,}만원" if spec.get("bonus_affects_calc") else "우대조건 없음"
        description = (
            f"{name} — GenRank 은행·뱅킹 {item['rank']}위({item['score']:.1f}점, 측정 주 {site.week}). "
            f"대표 파킹통장 {item['product_name']}: {bonus_txt}{rates_short}, {limit_short}. "
            f"공식 안내 확인일 {site.verified_on}."
        )

    edition_url = genrank_edition_url(key, site.week)
    edition_row = (
        f'<div class="row row--sub"><dt>GenRank 에디션 고정 주소 ({e(site.edition)})</dt>'
        f'<dd>{ext_link(edition_url, f"GenRank.com {site.edition} {CATEGORY_LABEL[key]} 에디션")}</dd></div>'
        if edition_url else ""
    )
    kv_html = "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in kv_rows)
    stats_html = "".join(f'<div><span>{e(k)}</span><strong>{e(v)}</strong></div>' for k, v in stats)

    body = f"""
<section class="brand-hero">
  <div class="wrap narrow">
    <p class="crumb"><a href="{prefix}">표지</a> / {e(item['category_label'])} / {e(name)}</p>
    <p class="kicker">GENRANK {e(CATEGORY_SHORT[key])} {item['rank']}위 · 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>{e(name)}</h1>
    <p class="lede">{e(lead)}</p>
    <div class="brand-stats">{stats_html}</div>
    <p class="meta-line">약관 확인 기준일 {e(site.verified_on)} · {e(item.get('verified_basis', '공식 상품 페이지 기준'))}</p>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>GenRank 순위 — 측정 주 {e(site.week)}</h2>
      <span class="src">출처: <a href="{e(item['category_url'])}" target="_blank" rel="noopener">GenRank.com {e(item['category_label'])}</a></span>
    </div>
    <dl class="ledger">
      <div class="row"><dt>카테고리 순위</dt><dd class="num">{item['rank']}위 / 전체 {cat['total']}개 브랜드</dd></div>
      <div class="row"><dt>GenRank 점수</dt><dd class="num">{item['score']:.4f}</dd></div>
      <div class="row"><dt>전주 대비</dt><dd class="{change_cls}">{e(change)}</dd></div>
      <div class="row"><dt>측정 주</dt><dd class="num">{e(site.week)} (전주 {e(site.prev_week)})</dd></div>
      <div class="row"><dt>기본 시나리오({e(dv_cond)})에서 내 조건 순위</dt><dd class="{dv_gap_cls}">{e(dv_gap_txt)} · {won(dv['net'])}</dd></div>
      <div class="row row--sub"><dt>GenRank 원본 페이지</dt><dd>{ext_link(item['genrank_url'], "GenRank.com에서 이 브랜드 보기")}</dd></div>
      {edition_row}
    </dl>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>공식 약관 요약 — 확인일 {e(site.verified_on)}</h2>
      <span class="src">출처: {ext_link(item['official_url'], item['official_url_label'])}</span>
    </div>
    <dl class="kv">{kv_html}</dl>
    {settings_html}
    {caution_html}
    {extra}
    {benefits}
    {unverified_html}
    <h3 style="margin-top:26px">공식 출처와 참고 출처</h3>
    {sources_html}
    <h3 style="margin-top:26px">이 페이지의 계산 가정</h3>
    <ul class="small muted">{"".join(f"<li>{e(n)}</li>" for n in method_notes) or "<li>별도 가정 없음</li>"}</ul>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>계산해 보기</h2>
      <span class="src">내 조건으로 검산</span>
    </div>
    {calc_panel}
    <div class="paper">
      <div class="paper-head"><span>{e(item['category_label'])} — AI 인용 출처 영수증 요약</span><span>측정 주 {e(site.week)}</span></div>
      <p class="small muted">{e(cite_sentence(cm, item['category_label']))}</p>
      {cite_ledger_rows(cm, item["category_label"])}
      <p class="result-links"><a href="{prefix}#citations">전체 인용 출처 영수증 보기</a><a href="{e(genrank_category_url(key))}" target="_blank" rel="noopener">GenRank.com {e(item['category_label'])} 원본</a></p>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>GenRank가 이 카테고리에서 측정한 질문</h2>
      <span class="src">질문 {cat['questions_total']}개 · 출처: GenRank.com</span>
    </div>
    {questions_html}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>같은 카테고리 브랜드</h2>
      <span class="src">측정 주 {e(site.week)}</span>
    </div>
    {others_html}
    <nav class="pager" aria-label="이전·다음">
      <a href="{prefix}">← 표지로</a>
      <a href="{calc_href}">{'카드 손익 영수증' if kind == 'card' else '예치금 이자 영수증'}으로 →</a>
    </nav>
  </div>
</section>"""

    return layout(site=site, title=title, description=description,
                  path=f"/brands/{item['slug']}/", prefix=prefix, current="brands",
                  body=body, jsonld=jsonld, og_type="article")


# ────────────────────────────── 기타 파일 ──────────────────────────────

def render_404(site: Site) -> str:
    # GitHub Pages 프로젝트 페이지처럼 서브경로(/<repo>/)에 배포되면
    # 404.html 은 사이트 루트가 아닌 서브경로 기준 URL 로 제공된다.
    prefix = f"{BASE_PATH}/" if BASE_PATH else "/"
    home_href = prefix
    card_href = f"{prefix}card/"
    bank_href = f"{prefix}bank/"
    body = f"""
<section class="hero"><div class="wrap narrow">
<p class="kicker">404</p>
<h1>그 영수증은 없습니다</h1>
<p class="lede">주소를 다시 확인하거나 표지에서 카드·은행 검산으로 이동하세요.</p>
<p class="result-links"><a href="{home_href}">표지로</a><a href="{card_href}">카드 손익 영수증</a><a href="{bank_href}">예치금 이자 영수증</a></p>
</div></section>"""
    return layout(site=site, title="페이지를 찾을 수 없습니다 — AI 1위 영수증", description="요청한 페이지가 없습니다.",
                  path="/404.html", prefix=prefix, current="", body=body)


def build_sitemap(site: Site) -> str:
    paths = [("/", "1.0"), ("/card/", "0.9"), ("/bank/", "0.9")]
    paths += [(f"/brands/{x['slug']}/", "0.7") for x in site.cards + site.banks]
    rows = "\n".join(
        f'  <url><loc>{e(SITE_URL + p)}</loc><lastmod>{e(site.verified_on)}</lastmod><priority>{pr}</priority></url>'
        for p, pr in paths
    )
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="#FAF9F6"/>
  <rect x="13" y="6" width="38" height="52" fill="none" stroke="#1C1917" stroke-width="3"/>
  <line x1="19" y1="18" x2="45" y2="18" stroke="#134E4A" stroke-width="4"/>
  <line x1="19" y1="28" x2="45" y2="28" stroke="#1C1917" stroke-width="2" stroke-dasharray="3 3"/>
  <line x1="19" y1="36" x2="45" y2="36" stroke="#1C1917" stroke-width="2" stroke-dasharray="3 3"/>
  <line x1="19" y1="44" x2="37" y2="44" stroke="#9F1239" stroke-width="2" stroke-dasharray="3 3"/>
  <line x1="19" y1="51" x2="45" y2="51" stroke="#1C1917" stroke-width="2" stroke-dasharray="3 3"/>
</svg>
"""


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build() -> dict:
    site = Site()
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # 정적 자산 복사
    (DIST_DIR / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(STATIC_DIR / "style.css", DIST_DIR / "assets" / "style.css")
    shutil.copy2(STATIC_DIR / "calculator.js", DIST_DIR / "assets" / "calculator.js")
    if not (STATIC_DIR / "og-image.png").exists():
        try:
            import make_og_image  # type: ignore
            make_og_image.make()
        except Exception as exc:  # noqa: BLE001
            raise SystemExit(f"og-image.png 가 없고 생성도 실패했습니다: {exc}")
    shutil.copy2(STATIC_DIR / "og-image.png", DIST_DIR / "og-image.png")
    write(DIST_DIR / "assets" / "favicon.svg", FAVICON_SVG)

    pages: list[tuple[str, Path, str]] = []
    write(DIST_DIR / "index.html", render_home(site))
    pages.append(("/", DIST_DIR / "index.html", "표지"))
    write(DIST_DIR / "card" / "index.html", render_card_page(site))
    pages.append(("/card/", DIST_DIR / "card" / "index.html", "카드 손익 영수증"))
    write(DIST_DIR / "bank" / "index.html", render_bank_page(site))
    pages.append(("/bank/", DIST_DIR / "bank" / "index.html", "예치금 이자 영수증"))
    for it in site.cards:
        p = DIST_DIR / "brands" / it["slug"] / "index.html"
        write(p, render_brand_page(site, it, "card"))
        pages.append((f"/brands/{it['slug']}/", p, it["display_name"]))
    for it in site.banks:
        p = DIST_DIR / "brands" / it["slug"] / "index.html"
        write(p, render_brand_page(site, it, "bank"))
        pages.append((f"/brands/{it['slug']}/", p, f"{it['display_name']} {it['product_name']}"))

    write(DIST_DIR / "404.html", render_404(site))
    write(DIST_DIR / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(DIST_DIR / "sitemap.xml", build_sitemap(site))
    write(DIST_DIR / ".nojekyll", "")

    return {"site": site, "pages": pages}


def build_warnings(site: Site) -> list[str]:
    """빌드 시 데이터 상태 경고를 모은다(실패가 아니라 운영자 확인용)."""
    warns: list[str] = []
    try:
        fetched = datetime.fromisoformat(site.fetched_at)
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        age_days = (datetime.now(timezone.utc) - fetched).days
        if age_days > 9:
            warns.append(f"GenRank 스냅샷이 {age_days}일 전에 받아온 것입니다(fetched_at {site.fetched_at}). 주간 갱신 워크플로(.github/workflows/update-genrank.yml)를 확인하세요.")
    except Exception:  # noqa: BLE001
        warns.append("스냅샷 meta.fetched_at 을 읽을 수 없습니다.")
    for key in CATEGORY_KEYS:
        cm = site.cite[key]
        if not cm["rows"]:
            warns.append(f"{key}: citations 도메인이 비어 있습니다.")
        if not site.category(key)["questions"]:
            warns.append(f"{key}: questions 가 비어 있습니다.")
        cat_week = site.category(key)["week_start"]
        if cat_week and cat_week != site.week:
            warns.append(f"{key}: rankings week_start={cat_week} 가 스냅샷 최신 주({site.week})와 다릅니다.")
    for it in site.cards + site.banks:
        if not it.get("checklist"):
            warns.append(f"{it['slug']}: checklist 가 비어 있습니다.")
    return warns


def main() -> int:
    info = build()
    site: Site = info["site"]
    pages = info["pages"]
    total_files = sum(1 for _ in DIST_DIR.rglob("*") if _.is_file())
    print(f"빌드 완료: {DIST_DIR}")
    print(f"  페이지 {len(pages)}개 (표지 1 · 계산기 2 · 브랜드 {len(site.cards) + len(site.banks)}) · 전체 파일 {total_files}개")
    print(f"  측정 주 {site.week} (전주 {site.prev_week}, 에디션 {site.edition}) · 약관 확인일 {site.verified_on}")
    for path, f, label in pages:
        print(f"  - {path:<36} {label}")
    for w in build_warnings(site):
        print(f"  [경고] {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
