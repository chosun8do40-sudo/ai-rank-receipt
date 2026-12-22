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
from datetime import date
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

CSS_VER = "2026-12-22b"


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
        out.append(
            '<div class="cite-row" role="row">'
            f'<div class="cite-domain" role="cell">{e(r["domain"])}<span class="cite-type">{e(r["bucket_label"])}</span></div>'
            f'<div class="cite-track" role="cell"><div class="cite-fill{fill_cls}" style="width:{w}%"></div></div>'
            f'<div class="cite-count" role="cell">{r["responses"]}</div>'
            '</div>'
        )
    out.append("</div>")
    return "".join(out)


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
  <p class="result-links"><a href="brands/{e(card_top['slug'])}/">공식 약관 요약과 순위 자세히</a><a href="card/">내 소비로 검산하기</a></p>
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
  <p class="result-links"><a href="brands/{e(bank_top['slug'])}/">금리·조건과 순위 자세히</a><a href="bank/">내 예치금으로 검산하기</a></p>
</div>"""

    # 기본 시나리오 검산 결과
    default_paper = f"""
<div class="paper" id="default-verdict">
  <div class="paper-head"><span>기본 시나리오 검산 결과</span><span>입력값을 바꾸면 바로 다시 계산합니다</span></div>
  <h3>카드 — 월 120만원 소비</h3>
  <p class="small muted">공과금 15만 · 주유 30만 · 생활/마트 25만 · 편의점 10만 · 해외결제 15만 · 기타 20만 · 마일 1마일 10원 · 유가 1,700원/L</p>
  <p class="verdict">{e(card_verdict)}</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 — {e(card_top['display_name'])} · 연 순혜택</dt><dd class="num">{won(d_card['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_card_item['display_name'])} · 연 순혜택</dt><dd class="num">{won(best_card['net'])} <span class="small {delta_cls(best_card['diff'])}">(AI 1위 대비 {signed_won(best_card['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(card_reason)}</p>
  <hr class="rule-dashed">
  <h3>은행 — 1,000만원 · 12개월 · 우대조건 충족</h3>
  <p class="small muted">파킹통장 세후 실수령 이자(이자소득세 15.4% 반영, 단리)</p>
  <p class="verdict">{e(bank_verdict)}</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 — {e(bank_top['display_name'])} {e(bank_top['product_name'])} · 세후 이자</dt><dd class="num">{won(d_bank['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_bank_item['display_name'])} {e(best_bank_item['product_name'])} · 세후 이자</dt><dd class="num">{won(best_bank['net'])} <span class="small {delta_cls(best_bank['diff'])}">(AI 1위 대비 {signed_won(best_bank['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(bank_reason)}</p>
  <p class="result-links"><a href="card/">내 소비로 카드 검산하기</a><a href="bank/">내 예치금으로 은행 검산하기</a></p>
</div>"""

    # AI 출처 신뢰도 영수증
    def cite_block(key: str, cm: dict, title: str, top_only: bool = True) -> str:
        rows = cm["top"] if top_only else cm["rows"]
        return f"""
<div class="paper">
  <div class="paper-head"><span>{e(title)} · AI 인용 출처 영수증</span><span>측정 주 {e(site.week)} · GenRank citations API</span></div>
  <h3>AI는 어디를 읽고 1위를 골랐나</h3>
  <p class="small muted">{e(cite_sentence(cm, title))}</p>
  {cite_ledger_rows(cm, title)}
  <hr class="rule-dashed">
  {cite_chart(rows, cm['max'])}
  {cite_key()}
  <p class="small muted" style="margin-top:8px">상위 {len(rows)}개 도메인 표시(도메인은 전체 {len(cm['rows'])}개). 한 응답이 여러 도메인을 인용하면 각각 집계됩니다. 공식 금융사 사이트는 도메인 이름으로 직접 분류했습니다 — GenRank의 type 분류에서는 'other'에 속합니다.</p>
  <p class="result-links"><a href="{e(genrank_category_url(key))}" target="_blank" rel="noopener">GenRank.com {e(CATEGORY_LABEL[key])} 원본 보기</a></p>
</div>"""

    cite_blocks = cite_block("services-financial-creditcards", c_cite, "신용카드") + cite_block("services-financial-banks", b_cite, "은행 및 뱅킹")

    # Top 6 목록
    def top_rows(items: list[dict], kind: str) -> str:
        out = ['<ol class="top-list">']
        for it in items:
            change, cls = rank_change(it["previous_rank"], it["rank"])
            if kind == "card":
                sub = f"{it['kind_label']} · {it['tagline']}"
            else:
                sub = f"{it['product_name']} · {it['rates']['max']}"
            out.append(
                '<li class="top-row">'
                f'<span class="rank">{it["rank"]:02d}</span>'
                f'<span class="name"><a href="brands/{e(it["slug"])}/">{e(it["display_name"])}</a></span>'
                f'<span class="score">{it["score"]:.1f}</span>'
                f'<span class="sub">{e(sub)}</span>'
                f'<span class="delta {cls}">{e(change)}</span>'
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

    jsonld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME,
         "url": SITE_URL + "/", "inLanguage": "ko-KR",
         "description": "GenRank AI 추천 순위를 카드·은행 공식 약관 숫자로 검산하는 무료 도구"},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "GenRank 신용카드 Top 6 (2026-12-20)",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.cards]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "GenRank 은행 및 뱅킹 Top 6 (2026-12-20)",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.banks]},
    ]

    body = f"""
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">GENRANK 측정 주 {e(site.week)} · 전주 {e(site.prev_week)} · 출처: GenRank.com</p>
    <h1>AI가 1위라고 했습니다.<br>내 지갑에서도 1위인지는<br>공식 약관으로 검산합니다.</h1>
    <p class="lede">「AI 1위 영수증」은 두 가지를 검산합니다. ① 내 소비·예치금 조건에서 AI 추천 1위와 실제 1위의 연 손익이 얼마나 달라지는지 카드·은행 공식 약관 숫자로 비교하고, ② AI가 1위를 고를 때 읽은 출처가 공식 금융사 사이트인지 네이버 블로그·카페인지 셉니다.</p>
    <div class="hero-actions">
      <a class="btn btn--primary" href="card/">내 소비로 카드 검산하기 →</a>
      <a class="btn btn--secondary" href="bank/">내 예치금으로 은행 검산하기 →</a>
    </div>
    <p class="meta-line">데이터: {ext_link(genrank_category_url(cc['key']), "GenRank.com 신용카드")} · {ext_link(genrank_category_url(bb['key']), "GenRank.com 은행 및 뱅킹")} (측정 주 {e(site.week)}) · 공식 약관 확인일 {e(site.verified_on)}</p>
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
    {top_rows(site.cards, "card")}
    <div class="section-head" style="margin-top:28px">
      <h2>GenRank Top 6 — 은행 및 뱅킹</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 전체 {bb['total']}개 브랜드 · 출처: <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {top_rows(site.banks, "bank")}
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
          <li>최종 결정 전에는 각 카드사·은행 공식 상품 페이지와 상품설명서를 확인하세요. 이 사이트는 금융상품 가입·발급을 권유하지 않습니다.</li>
        </ul>
      </div>
    </details>
  </div>
</section>"""

    return layout(
        site=site,
        title=f"{SITE_NAME} — AI가 고른 1위 카드·은행, 공식 약관으로 검산",
        description=f"GenRank 측정 주 {site.week} AI 1위 신용카드({card_top['display_name']})·은행({bank_top['display_name']})을 공식 연회비·금리·한도 약관으로 검산합니다. 내 소비·예치금 기준 연 순혜택과 세후 이자, AI 인용 출처(네이버 블로그 vs 공식 금융사) 공개.",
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
        result_blocks.append(f"""
<article class="result{' is-best' if is_best else ''}" data-slug="{e(it['slug'])}">
  <header class="result-head">
    <span class="rank">{it['rank']:02d}</span>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['display_name'])}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['kind_label'])}</span></span>
  </header>
  <p class="result-meta">GenRank {it['score']:.1f}점 · <span class="{change_cls}">{e(change)}</span> · {e(it['annual_fee']['display'])} · {e(it['performance']['display'])}</p>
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
    <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener">GenRank 원본</a>
  </p>
</article>""")

    app_data = {
        "week": site.week,
        "verified_on": site.verified_on,
        "cards": [
            {
                "slug": it["slug"], "rank": it["rank"], "score": it["score"],
                "name": it["display_name"], "calc_params": it["calc_params"],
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
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">신용카드 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>카드 손익 영수증</h1>
    <p class="lede">월 소비 항목을 입력하면 GenRank 신용카드 Top 6(측정 주 {e(site.week)}) 각각의 예상 연 순혜택(연 혜택 − 연회비)과 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{e(ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다.</p>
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
    </div>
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

<script id="app-data" type="application/json">{json.dumps(app_data, ensure_ascii=False)}</script>
<script src="{prefix}assets/calculator.js?v={CSS_VER}"></script>
<script>
(function () {{
  var data = JSON.parse(document.getElementById('app-data').textContent);
  var fmt = new Intl.NumberFormat('ko-KR');
  function won(n) {{ return fmt.format(n) + '원'; }}
  function signed(n) {{ return n > 0 ? '+' + fmt.format(n) + '원' : (n < 0 ? '−' + fmt.format(Math.abs(n)) + '원' : '0원'); }}
  function deltaCls(n) {{ return n > 0 ? 'delta-plus' : (n < 0 ? 'delta-minus' : 'delta-zero'); }}
  var nums = Array.prototype.slice.call(document.querySelectorAll('[data-num]'));
  var ranges = Array.prototype.slice.call(document.querySelectorAll('[data-range]'));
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
  function render() {{
    var out = Calculator.calcCards(readInput(), data.cards);
    document.querySelector('[data-out="sumCats"]').textContent = won(out.input.sumCats);
    document.querySelector('[data-out="other"]').textContent = won(out.input.other);
    document.querySelector('[data-out="bestNet"]').textContent = won(out.bestNet);
    var bestCard = data.cards.filter(function (c) {{ return c.slug === out.bestSlug; }})[0];
    document.querySelector('[data-out="bestName"]').textContent = bestCard ? bestCard.name : '—';
    var warn = document.querySelector('[data-out="warn"]');
    if (out.input.totalAdjusted) {{
      warn.hidden = false;
      warn.textContent = '카테고리 합계(' + won(out.input.sumCats) + ')가 월 총액보다 커서 월 총액을 합계로 적용했습니다.';
    }} else {{
      warn.hidden = true;
      warn.textContent = '';
    }}
    out.results.forEach(function (r) {{
      var art = document.querySelector('.result[data-slug="' + r.slug + '"]');
      if (!art) return;
      art.querySelector('[data-field="annualBenefit"]').textContent = won(r.annualBenefit);
      art.querySelector('[data-field="annualFee"]').textContent = '−' + won(r.annualFee);
      art.querySelector('[data-field="net"]').textContent = won(r.net);
      var diffEl = art.querySelector('[data-field="diff"]');
      diffEl.textContent = signed(r.diff);
      diffEl.className = 'num ' + deltaCls(r.diff);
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
  }}
  nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
  ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
  var reset = document.querySelector('[data-reset]');
  if (reset) reset.addEventListener('click', function () {{
    Object.keys(Calculator.DEFAULTS.card).forEach(function (k) {{
      var el = document.querySelector('[data-num="' + k + '"]');
      var rg = document.querySelector('[data-range="' + k + '"]');
      if (el) el.value = Calculator.DEFAULTS.card[k];
      if (rg) rg.value = Calculator.DEFAULTS.card[k];
    }});
    render();
  }});
  render();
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
        result_blocks.append(f"""
<article class="result{' is-best' if is_best else ''}" data-slug="{e(it['slug'])}">
  <header class="result-head">
    <span class="rank">{it['rank']:02d}</span>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['product_name']) if it['product_name'].startswith(it['display_name']) else e(it['display_name']) + ' <span class="muted">' + e(it['product_name']) + '</span>'}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['product_kind'])}</span></span>
  </header>
  <p class="result-meta">GenRank {it['score']:.1f}점 · <span class="{change_cls}">{e(change)}</span> · <span data-field="applied">{e(applied_text(r, it))}</span></p>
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
    <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener">GenRank 원본</a>
  </p>
</article>""")

    app_data = {
        "week": site.week,
        "verified_on": site.verified_on,
        "banks": [
            {
                "slug": it["slug"], "rank": it["rank"], "score": it["score"],
                "name": it["full_name"],
                "calc_spec": it["calc_spec"],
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
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">은행 및 뱅킹 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>예치금 이자 영수증</h1>
    <p class="lede">예치금·예치기간·우대조건 충족 여부를 입력하면 GenRank 은행·뱅킹 Top 6(측정 주 {e(site.week)})의 대표 파킹통장 세후 실수령 이자(이자소득세 15.4% 반영)와 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{e(ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다.</p>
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
    </div>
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

<script id="app-data" type="application/json">{json.dumps(app_data, ensure_ascii=False)}</script>
<script src="{prefix}assets/calculator.js?v={CSS_VER}"></script>
<script>
(function () {{
  var data = JSON.parse(document.getElementById('app-data').textContent);
  var fmt = new Intl.NumberFormat('ko-KR');
  function won(n) {{ return fmt.format(n) + '원'; }}
  function signed(n) {{ return n > 0 ? '+' + fmt.format(n) + '원' : (n < 0 ? '−' + fmt.format(Math.abs(n)) + '원' : '0원'); }}
  function deltaCls(n) {{ return n > 0 ? 'delta-plus' : (n < 0 ? 'delta-minus' : 'delta-zero'); }}
  var nums = Array.prototype.slice.call(document.querySelectorAll('[data-num]'));
  var ranges = Array.prototype.slice.call(document.querySelectorAll('[data-range]'));
  var preferEl = document.getElementById('chk-prefer');
  function readInput() {{
    var v = {{ prefer: preferEl.checked }};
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
  function bankLines(r, bank, inp) {{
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
  function render() {{
    var out = Calculator.calcBanks(readInput(), data.banks);
    document.querySelector('[data-out="days"]').textContent = out.input.days + '일';
    document.querySelector('[data-out="bestNet"]').textContent = won(out.bestNet);
    var best = data.banks.filter(function (b) {{ return b.slug === out.bestSlug; }})[0];
    document.querySelector('[data-out="bestName"]').textContent = best ? best.name : '—';
    var bySlug = {{}};
    data.banks.forEach(function (b) {{ bySlug[b.slug] = b; }});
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
      bankLines(r, bank, out.input).forEach(function (ln) {{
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
  }}
  nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
  ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); render(); }}); }});
  preferEl.addEventListener('change', render);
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
  var reset = document.querySelector('[data-reset]');
  if (reset) reset.addEventListener('click', function () {{
    var d = Calculator.DEFAULTS.bank;
    document.querySelector('[data-num="principal"]').value = d.principal;
    document.querySelector('[data-range="principal"]').value = d.principal;
    document.querySelector('[data-num="months"]').value = d.months;
    document.querySelector('[data-range="months"]').value = d.months;
    preferEl.checked = d.prefer;
    render();
  }});
  render();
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
        f'<li><span class="lbl">GenRank 질문 점수 {(q.get("rank") or {}).get("score", 0):g} · {e((q.get("intent") or "일반"))}</span>{e(q["text"])}</li>'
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
      <div class="row row--sub"><dt>GenRank 원본 페이지</dt><dd>{ext_link(item['genrank_url'], "GenRank.com에서 이 브랜드 보기")}</dd></div>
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
      <p class="result-links"><a href="{prefix}#citations">전체 인용 출처 영수증 보기</a></p>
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


def main() -> int:
    info = build()
    site: Site = info["site"]
    pages = info["pages"]
    total_files = sum(1 for _ in DIST_DIR.rglob("*") if _.is_file())
    print(f"빌드 완료: {DIST_DIR}")
    print(f"  페이지 {len(pages)}개 (표지 1 · 계산기 2 · 브랜드 {len(site.cards) + len(site.banks)}) · 전체 파일 {total_files}개")
    print(f"  측정 주 {site.week} (전주 {site.prev_week}) · 약관 확인일 {site.verified_on}")
    for path, f, label in pages:
        print(f"  - {path:<36} {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
