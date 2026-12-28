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

import csv
import html
import io
import json
import math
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
SITE_NAME = "AI 오추천 손실액 영수증"
SITE_TAGLINE = "AI vs 내 지갑 역전 시뮬레이터"
SITE_BRAND = "AI 맹점 감사 영수증"  # v13 첫 화면 정체성 — AI 1위 적중률·맹점 지수 실측을 맨 앞에
PROMO_END = "2026-12-31"
BUILD_DATE = "2026-12-28"  # v13 빌드 기준일 — 프로모션 D-day·.ics 알림 일정 기준
CATEGORY_KEYS = ["services-financial-creditcards", "services-financial-banks"]
CATEGORY_LABEL = {"services-financial-creditcards": "신용카드", "services-financial-banks": "은행 및 뱅킹"}
CATEGORY_SHORT = {"services-financial-creditcards": "신용카드", "services-financial-banks": "은행·뱅킹"}
CATEGORY_PATH = {"services-financial-creditcards": "creditcards", "services-financial-banks": "banks"}
CATEGORY_PATH_KO = {"services-financial-creditcards": "신용카드", "services-financial-banks": "은행·뱅킹"}

TYPE_KO = {
    "portal": "포털", "social": "소셜", "community": "커뮤니티", "directory": "디렉터리",
    "shopping": "쇼핑", "media": "언론", "reference": "레퍼런스", "public": "공공", "other": "기타",
}

# GenRank models[].model_id → 화면 표기
MODEL_LABEL = {
    "openai/gpt-6-luna": "GPT-6 Luna",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "serpapi/naver-ai-overview": "네이버 AI 개요",
    "serpapi/naver-ai-mode": "네이버 AI 모드",
    "serpapi/google-ai-overview": "구글 AI 개요",
}

# AI 질문 유형 분류 — 활성 질문 텍스트에 아래 키워드가 있으면 위에서부터 먼저 맞는 유형으로 분류한다.
# (사람이 읽고 검증할 수 있도록 키워드 규칙을 코드와 /bias/ 방법론 절에 그대로 공개한다.)
QUESTION_TYPES = [
    ("comparison", "비교", [" vs ", "vs", "비교", "차이", "대신", "중에 뭐", "중 어디"]),
    ("conditional", "조건별 추천", ["사회초년생", "해외여행", "여행", "전월 실적", "전월실적", "실적 조건", "항공", "마일리지", "주유", "모임통장", "개인사업자", "소상공인", "환전"]),
    ("fee_benefit", "수수료·혜택", ["혜택", "연회비", "금리", "이자", "수수료", "할인", "적립"]),
    ("general", "일반 추천", []),
]
QUESTION_TYPE_LABEL = {code: label for code, label, _ in QUESTION_TYPES}
QUESTION_TYPE_ORDER = ["general", "conditional", "fee_benefit", "comparison"]


def classify_question(text: str) -> str:
    low = str(text).lower()
    for code, _label, keys in QUESTION_TYPES:
        if any(k.lower() in low for k in keys):
            return code
    return "general"


def model_label(model_id: str) -> str:
    return MODEL_LABEL.get(model_id, model_id.split("/")[-1])


def to_csv(headers: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(headers)
    for r in rows:
        w.writerow(["" if v is None else v for v in r])
    return buf.getvalue()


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


def genrank_slug_url(site: "Site", slug: str) -> str:
    """로컬 상품 slug → 해당 상품의 GenRank.com 공개 브랜드 페이지 URL."""
    for it in site.cards + site.banks:
        if it["slug"] == slug:
            return it["genrank_url"]
    return genrank_category_url("services-financial-creditcards")


def gr_name_link(url: str, text: str) -> str:
    """v11: 데이터 옆에 붙는 항목별 GenRank.com 인라인 링크 — 이름 자체가 링크다."""
    return f'<a class="gr-name" href="{e(url)}" target="_blank" rel="noopener" title="GenRank.com에서 보기">{e(text)}</a>'


def genrank_domain_link(row: dict) -> str:
    """인용 도메인 행 → AI가 실제로 인용한 첫 페이지 URL (없으면 도메인 이름만)."""
    urls = row.get("urls") or []
    if urls:
        return f'<a class="gr-name" href="{e(urls[0]["url"])}" target="_blank" rel="noopener">{e(row["domain"])}</a>'
    return e(row["domain"])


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
        prev_path = DATA_DIR / "prev_week_scores.json"
        self.prev_scores = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else None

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

CSS_VER = "2026-12-28a"


def switch_chart_svg(plan: dict) -> str:
    """순수 인라인 SVG — 12개월 누적 순이익 곡선 (calculator.js 의 switchSvg 와 같은 좌표 규칙)."""
    W, H, L, R, T, B = 560, 250, 64, 20, 26, 38
    months = plan.get("months") or 12
    ser = plan.get("series") or []
    min_v = min([0.0] + [p["cur"] for p in ser] + [p["best"] for p in ser])
    max_v = max([1.0] + [p["cur"] for p in ser] + [p["best"] for p in ser])
    span = max_v - min_v
    raw_step = span / 5.0
    mag = 10.0 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    step = (1 if norm <= 1.5 else 2 if norm <= 3 else 5 if norm <= 7 else 10) * mag
    y_min = math.floor(min_v / step) * step
    y_max = math.ceil(max_v / step) * step
    if y_max == y_min:
        y_max = y_min + step

    def x(m):
        return L + (W - L - R) * m / months

    def y(v):
        return T + (y_max - v) / (y_max - y_min) * (H - T - B)

    def r1(v):
        return f"{round(v, 1):.1f}".rstrip("0").rstrip(".")

    def fmt_tick(v):
        if v == 0:
            return "0"
        sign = "−" if v < 0 else ""
        a = abs(v)
        if a >= 10000:
            return sign + str(int(math.floor(a / 10000 + 0.5))) + "만"
        return sign + str(int(math.floor(a + 0.5)))

    def fmt_short(v):
        sign = "−" if v < 0 else ""
        a = abs(int(math.floor(v + 0.5)))
        if a >= 10000:
            man = round(a / 10000, 1)
            txt = f"{int(man):,}" if man == int(man) else f"{man:,.1f}"
            return sign + txt + "만원"
        return sign + f"{a:,}" + "원"

    out = []
    out.append(f'<svg class="curve-svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="curveTitle curveDesc" xmlns="http://www.w3.org/2000/svg">')
    out.append('<title id="curveTitle">지금 그대로 1년 쓰기 vs 이 조건 1위로 갈아타기 — 12개월 누적 순이익 곡선</title>')
    be_txt = f", {plan['breakEven']}개월째부터 흑자 전환." if plan.get("breakEven") else ", 12개월 안에 회수되지 않음."
    out.append(f'<desc id="curveDesc">0개월(연회비 차감 직후) {fmt_short(ser[0]["cur"])} 대 {fmt_short(ser[0]["best"])}, 12개월째 {fmt_short(plan["cur12"])} 대 {fmt_short(plan["best12"])}, 12개월 차이 {fmt_short(plan["diff12"])}{be_txt}</desc>')
    gv = y_min
    while gv <= y_max + 0.5:
        stroke = "#1c1917" if gv == 0 else "#e7e5e4"
        sw = "1.2" if gv == 0 else "1"
        out.append(f'<line x1="{L}" y1="{r1(y(gv))}" x2="{W - R}" y2="{r1(y(gv))}" stroke="{stroke}" stroke-width="{sw}"/>')
        out.append(f'<text class="lbl-axis" x="{L - 6}" y="{r1(y(gv) + 4)}" text-anchor="end" font-size="11" fill="#57534e">{fmt_tick(gv)}</text>')
        gv += step
    for m in (0, 3, 6, 9, months):
        lab = f"{m}개월" if m == months else str(m)
        out.append(f'<text class="lbl-axis" x="{r1(x(m))}" y="{H - 12}" text-anchor="middle" font-size="11" fill="#57534e">{lab}</text>')
    pts_cur = [f"{r1(x(p['m']))},{r1(y(p['cur']))}" for p in ser]
    pts_best = [f"{r1(x(p['m']))},{r1(y(p['best']))}" for p in ser]
    out.append(f'<polyline fill="none" stroke="#9f1239" stroke-width="2" stroke-dasharray="6 4" points="{" ".join(pts_cur)}"/>')
    out.append(f'<polyline fill="none" stroke="#134e4a" stroke-width="2.6" points="{" ".join(pts_best)}"/>')
    if plan.get("breakEven"):
        be = plan["breakEven"]
        bp = ser[be]
        bx, by = x(be), y(bp["best"])
        out.append(f'<line x1="{r1(bx)}" y1="{T}" x2="{r1(bx)}" y2="{H - B}" stroke="#134e4a" stroke-width="1" stroke-dasharray="3 3"/>')
        out.append(f'<circle cx="{r1(bx)}" cy="{r1(by)}" r="4" fill="#134e4a"/>')
        tx = min(max(bx, L + 56), W - R - 56)
        out.append(f'<text class="lbl-be" x="{r1(tx)}" y="{T - 8}" text-anchor="middle" font-size="11" font-weight="700" fill="#134e4a">흑자 전환 {be}개월</text>')
    hi_best = plan["best12"] >= plan["cur12"]
    gap_end = abs(y(plan["best12"]) - y(plan["cur12"]))
    best_dy, cur_dy = -10, -8
    if gap_end < 16:
        if hi_best:
            cur_dy = 20
        else:
            best_dy = 20
    out.append(f'<text class="lbl-end" x="{r1(x(months) - 4)}" y="{r1(y(plan["best12"]) + best_dy)}" text-anchor="end" font-size="11" font-weight="700" fill="#134e4a">이 조건 1위 {fmt_short(plan["best12"])}</text>')
    out.append(f'<text class="lbl-end" x="{r1(x(months) - 4)}" y="{r1(y(plan["cur12"]) + cur_dy)}" text-anchor="end" font-size="11" font-weight="700" fill="#9f1239">지금 그대로 {fmt_short(plan["cur12"])}</text>')
    out.append("</svg>")
    return "".join(out)


def curve_table_html(plan: dict) -> str:
    rows = []
    for p in plan["series"]:
        label = "0개월 (연회비 차감 직후)" if p["m"] == 0 else f"{p['m']}개월"
        dcls = delta_cls(p["diff"])
        rows.append(
            f'<tr><th scope="row">{label}</th><td class="num">{won(p["cur"])}</td>'
            f'<td class="num">{won(p["best"])}</td><td class="num {dcls}">{signed_won(p["diff"])}</td></tr>'
        )
    return (
        '<table class="curve-table"><caption>12개월 누적 순이익 표 — 지금 그대로(AI 1위 기본) vs 이 조건 1위로 갈아타기</caption>'
        '<thead><tr><th scope="col">개월</th><th scope="col">지금 그대로 누적</th><th scope="col">이 조건 1위 누적</th><th scope="col">차이</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def break_even_sentence(plan: dict) -> str:
    """손익분기점 한 줄 결론."""
    if plan.get("breakEven"):
        be = plan["breakEven"]
        be_row = plan["series"][be]
        return (
            f"{be}개월째부터 흑자 전환 — {be}개월째 누적 차이 {signed_won(be_row['diff'])}, "
            f"12개월 누적 {signed_won(plan['diff12'])}"
        )
    if plan.get("diff12", 0) > 0:
        return f"12개월 안에 흑자 전환은 없지만 12개월 누적 차이는 {signed_won(plan['diff12'])}입니다"
    if plan.get("sameCard") and plan.get("sameBank"):
        return f"이미 이 조건 1위 상품을 쓰고 있습니다 — 갈아탈 이유 없음 (12개월 차이 {signed_won(plan['diff12'])})"
    return f"12개월 안에 회수되지 않습니다 — 12개월 누적 차이 {signed_won(plan['diff12'])}"


def switch_verdict_sentence(plan: dict) -> str:
    if plan.get("sameCard") and plan.get("sameBank"):
        return "이미 이 상황의 1위 카드·통장을 쓰고 있습니다 — 연회비·이자 차이로 생기는 오추천 손실액이 0원입니다."
    return (
        f"지금 쓰는 카드·통장 그대로 1년 쓰면 {won(plan['cur12'])}, 이 조건 1위로 갈아타면 {won(plan['best12'])} — "
        f"12개월 누적 차이 {signed_won(plan['diff12'])}."
    )


def og_image_rel_path(page_path: str) -> str:
    """페이지 경로 → 사이트 루트 기준 고유 og:image 파일 경로(37페이지 각각 1장)."""
    if page_path == "/":
        return "og/og-home.png"
    if page_path in ("/card/", "/bank/", "/bias/"):
        return f"og/og-{page_path.strip('/')}.png"
    if page_path.startswith("/brands/"):
        parts = page_path.strip("/").split("/")
        if len(parts) >= 2:
            return f"og/og-brand-{parts[1]}.png"
    if page_path.startswith("/category/"):
        parts = page_path.strip("/").split("/")
        if len(parts) >= 2:
            return f"og/og-category-{parts[1]}.png"
    if page_path.startswith("/q/"):
        parts = page_path.strip("/").split("/")
        if len(parts) >= 2:
            return f"og/og-q-{parts[1]}.png"
    return "og-image.png"


def head(title: str, description: str, path: str, prefix: str, jsonld: list | None = None,
         og_type: str = "website") -> str:
    canonical = SITE_URL + path
    og_image = SITE_URL + "/" + og_image_rel_path(path)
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
<meta property="og:image:alt" content="{e(title)}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{e(og_image)}">
<meta name="twitter:image:alt" content="{e(title)}">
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
    <a class="brand" href="{home_href}">{e(SITE_BRAND)} <span class="brand-no">{e(SITE_NAME)} · {e(SITE_TAGLINE)}</span></a>
    <nav aria-label="주요 메뉴">
      {nav(home_href, "표지", current == "home")}
      {nav(prefix + "card/", "카드 검산", current == "card")}
      {nav(prefix + "bank/", "은행 검산", current == "bank")}
      {nav(home_href + "#switch", "갈아타기 손익분기", current == "switch")}
      {nav(prefix + "bias/", "근거 데이터", current == "bias")}
    </nav>
  </div>
</header>"""


def site_footer(prefix: str, site: Site, path: str = "/") -> str:
    source_bar = ""
    if path != "/404.html":
        canonical = SITE_URL + path
        og_url = SITE_URL + "/" + og_image_rel_path(path)
        source_bar = (
            '<p class="page-source" data-page-source>'
            f'이 페이지 라이브 URL <a href="{e(canonical)}">{e(canonical)}</a> · '
            f'canonical 같은 주소 · og:image 1200×630 <a href="{e(og_url)}">{e(og_url)}</a> · '
            'HTTP 200 (2026-12-22 검증)</p>'
        )
    return f"""<footer class="site-foot">
  <div class="wrap">
    <div class="foot-grid">
      <p><strong>{e(SITE_NAME)}</strong> — {e(SITE_TAGLINE)} · AI 오추천 손실액 영수증 + 12개월 누적 손익 · 갈아타기 손익분기점 시뮬레이터 · GenRank 개발 트랙 출품작 (c_15)</p>
      <p>데이터 기준 주 {e(site.week)} (전주 {e(site.prev_week)}) · 약관 확인일 {e(site.verified_on)} · 출처: GenRank.com</p>
    </div>
    {source_bar}
    <p><a href="{prefix}bias/">주간 변동·출처 근거 데이터</a> — GenRank citations·questions API 전수 분석, AI 1위 적중 성적표·AI 맹점 갭 표, 전주 대비 순위·점수 변화, CSV/JSON 내보내기.</p>
    <p><a href="{prefix}#design-rules">꾸밈 규칙·화면 자료</a> · <a href="{prefix}#states">예외 상태 3종(빈 결과·느린 응답·API 오류)</a> · <a href="{prefix}#loss-receipt">AI 오추천 손실액 영수증</a></p>
    <p><a href="{prefix}category/creditcards/">신용카드 카테고리 페이지</a> · <a href="{prefix}category/banks/">은행·뱅킹 카테고리 페이지</a> · <a href="{prefix}#questions">질문별 페이지(/q/{{slug}}/)</a></p>
    <p><a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/route-map.md" target="_blank" rel="noopener"><code>docs/route-map.md</code> — 37페이지 + og:image 37종 74 URL HTTP 200 실측표</a> · <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/README.md" target="_blank" rel="noopener">README — Quickstart·GenRank API v2 경로 표·getComputedStyle 실측</a></p>
    <p>GenRank 순위·점수·인용 데이터: {ext_link(genrank_category_url("services-financial-creditcards"), "GenRank.com 신용카드")} · {ext_link(genrank_category_url("services-financial-banks"), "GenRank.com 은행 및 뱅킹")} (측정 주 {e(site.week)}, 출처: GenRank.com). 공식 약관 수치는 각 카드사·은행 공식 상품 페이지·상품설명서에서 {e(site.verified_on)} 기준으로 확인했습니다.</p>
    <p>계산 결과는 입력한 가정에 따른 비교용 추정치입니다. 이 사이트는 금융상품의 가입·발급·투자를 권유하지 않으며, 실제 약관·혜택·금리는 각 금융사 공식 상품설명서와 약관이 우선합니다.</p>
  </div>
</footer>"""


def layout(*, site: Site, title: str, description: str, path: str, prefix: str, current: str,
           body: str, jsonld: list | None = None, og_type: str = "website") -> str:
    body_cls = ' class="has-print-receipt"' if "data-print-receipt" in body else ""
    return (
        head(title, description, path, prefix, jsonld, og_type)
        + f"\n<body{body_cls}>\n"
        + site_header(prefix, current)
        + '\n<main id="main">\n'
        + body
        + "\n</main>\n"
        + site_footer(prefix, site, path)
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
  var errDemo = false;
  try { errDemo = /[?&]error=1(&|$)/.test(String(location.search || '')); } catch (e) { errDemo = false; }
  if (errDemo) {
    window.__c15errDemo = true;
    window.__c15fail('API 오류 — GenRank API 응답 오류 데모(?error=1): API가 503으로 응답해 계산 데이터를 불러오지 못했습니다.');
  } else {
    window.setTimeout(function () {
      var slowDemo = false;
      try { slowDemo = /[?&]slow=1(&|$)/.test(String(location.search || '')); } catch (e) { slowDemo = false; }
      if (!window.__c15ready) window.__c15fail('느린 응답 — 계산 스크립트 응답이 3초 이상 지연되고 있습니다(3초 타임아웃). 네트워크 상태를 확인하고 다시 시도해 주세요.' + (slowDemo ? ' (?slow=1 지연 테스트 데모 — 잠시 후 자동으로 다시 계산됩니다)' : ''));
    }, 3000);
  }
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
    var boxes = [];
    Array.prototype.slice.call(document.querySelectorAll('[data-ck-group]')).forEach(function (g) {
      if (g.hidden) return;
      Array.prototype.slice.call(g.querySelectorAll('[data-ck]')).forEach(function (b) { boxes.push(b); });
    });
    if (!boxes.length) { out.textContent = ''; return; }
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
  function c15ShowGroup(slugs) {
    if (typeof slugs === 'string') slugs = [slugs];
    var title = '';
    Array.prototype.slice.call(document.querySelectorAll('[data-ck-group]')).forEach(function (g) {
      var show = slugs.indexOf(g.getAttribute('data-ck-group')) >= 0;
      g.hidden = !show;
      if (show && !title) title = g.getAttribute('data-ck-label') || '';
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
    off_names = " · ".join(f'{genrank_domain_link(r)}({r["responses"]})' for r in cm["official_domains"]) or "없음"
    naver_rows = [r for r in cm["rows"] if r["bucket"] == "naver"][:2]
    naver_names = " · ".join(f'{genrank_domain_link(r)}({r["responses"]})' for r in naver_rows) or "없음"
    return f"""
<dl class="ledger">
  <div class="row"><dt>AI 응답 수 (질문 {cm['asked'] // max(cm['models'], 1)}개 × 모델 {cm['models']}개)</dt><dd class="num">{cm['asked']}개</dd></div>
  <div class="row"><dt>출처를 인용한 응답</dt><dd class="num">{cm['cited']}개</dd></div>
  <div class="row"><dt>인용 응답 수 합계 (상위 {len(cm['rows'])}개 도메인)</dt><dd class="num">{cm['total']}건</dd></div>
  <div class="row row--total"><dt>공식 금융사 사이트 인용</dt><dd class="num">{cm['official']}건 · {pct(cm['official'], cm['total'])}</dd></div>
  <div class="row"><dt>네이버 블로그·카페 인용</dt><dd class="num">{cm['naver']}건 · {pct(cm['naver'], cm['total'])}</dd></div>
  <div class="row"><dt>그 외 비교 서비스·커뮤니티·언론·포털 등</dt><dd class="num">{cm['other']}건 · {pct(cm['other'], cm['total'])}</dd></div>
  <div class="row row--sub"><dt>공식 금융사 도메인 (인용 원문 링크)</dt><dd class="num">{off_names}</dd></div>
  <div class="row row--sub"><dt>네이버 블로그·카페 도메인 (인용 원문 링크)</dt><dd class="num">{naver_names}</dd></div>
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
        "id": "parking", "label": "목돈 1,000만 원 파킹 대기", "detail": "주유 25만·월 100만",
        "card": {"total": 1000000, "utility": 120000, "fuel": 250000, "mart": 200000, "convenience": 80000, "overseas": 100000, "mileValue": 10, "fuelPrice": 1700},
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


# 빈 입력 상태 데모(?empty=1)의 조건 — 월 소비 0원·예치금 0원 (calculator.js 의 EMPTY_SCENARIO 와 동일)
EMPTY_CONDITION = {
    "id": "empty", "label": "빈 입력 상태(?empty=1)",
    "card": {"total": 0, "utility": 0, "fuel": 0, "mart": 0, "convenience": 0, "overseas": 0, "mileValue": 10, "fuelPrice": 1700},
    "bank": {"principal": 0, "months": 12, "prefer": True},
}


def _short_man(v) -> str:
    n = int(round(float(v)))
    if n >= 100000000:
        return f"{n / 100000000:g}억"
    if n >= 10000:
        return f"{n / 10000:,.0f}만"
    return f"{n:,}원"


def receipt_cond_short(sc: dict) -> str:
    """영수증 상단 입력값 요약 줄 — 예: 월 120만 · 주유 30만 · 목돈 1,000만 · 우대 충족 (calculator.js condSummary 와 동일)."""
    s = calc.normalize_card_input(sc["card"])
    b = calc.normalize_bank_input(sc["bank"])
    cats = (("fuel", "주유"), ("overseas", "해외"), ("mart", "마트"), ("utility", "공과금"), ("convenience", "편의점"))
    top = None
    for key, label in cats:
        if s[key] > 0 and (top is None or s[key] > top[1]):
            top = (label, s[key])
    parts = [f"월 {s['effectiveTotal'] / 10000:g}만"]
    if top:
        parts.append(f"{top[0]} {top[1] / 10000:g}만")
    parts.append(f"목돈 {_short_man(b['principal'])}")
    parts.append("우대 충족" if b["prefer"] else "우대 미충족")
    return " · ".join(parts)


def receipt_why_text(ai_card: str, ai_bank: str, best_card: str, best_bank: str, diff) -> str:
    return (
        f"AI 1위 {ai_card} + {ai_bank}를 그대로 쓰면 내 조건 1위 {best_card} + {best_bank} 대비 "
        f"연 {signed_won(diff)}이 적습니다"
    )


def receipt_now_text(best_card: str, best_bank: str, cur_card: str, cur_bank: str, plan: dict) -> str:
    return (
        f"내 조건 1위 {best_card} + {best_bank} · 지금 그대로({cur_card} + {cur_bank}) "
        f"12개월 누적 {won(plan['cur12'])} → 갈아타면 {won(plan['best12'])} ({signed_won(plan['diff12'])})"
    )


AUDIT_PROFILE_SHORT = {"commute": "자차 출퇴근", "travel": "해외여행·직구", "parking": "목돈 파킹", "firstcard": "사회초년생"}


def signed_gap(g: float) -> str:
    """순위 갭(계단) 표기 — +2.50 / −3.75."""
    if g > 0:
        return f"+{abs(g):.2f}"
    if g < 0:
        return f"−{abs(g):.2f}"
    return "0.00"


def audit_facts(site: "Site", audit: dict, c_cite: dict, b_cite: dict) -> dict:
    """AI 1위 적중 성적표 문장·수치 — 홈·/bias/·JSON-LD·FAQ·제출 설명이 같은 실측값을 쓴다."""
    n = audit["n"]
    hits, hr = audit["hits"], audit["hitRate"]
    loss, bs = audit["loss"], audit["blindSpot"]
    over, under = audit["overrated"], audit["underrated"]
    rc = (c_cite["naver"] / c_cite["official"]) if c_cite["official"] else 0.0
    rb = (b_cite["naver"] / b_cite["official"]) if b_cite["official"] else 0.0
    c_off, c_nav = pct(c_cite["official"], c_cite["total"]), pct(c_cite["naver"], c_cite["total"])
    b_off, b_nav = pct(b_cite["official"], b_cite["total"]), pct(b_cite["naver"], b_cite["total"])
    hit_line = (
        f"AI 1위 적중률: 카드 {hits['card']}/{n} · 파킹통장 {hits['bank']}/{n} · 통합 지갑 {hits['wallet']}/{n} "
        f"({hr['cellsTotal']}칸 중 {hr['cellsHit']}칸 = {hr['overall']}%)"
    )
    blind_line = (
        f"AI 맹점 지수 {bs['overall']:.2f}계단 = 12개 상품의 |AI 순위 − 4개 프로필 평균 실제 순위| 평균 "
        f"(카드 {bs['card']:.2f} · 은행 {bs['bank']:.2f}, 0=완전 일치·5=최대)"
    )
    combined = (
        f"AI는 1위를 고를 때 공식 금융사(신용카드 {c_off}·은행 {b_off})보다 네이버 블로그·카페(신용카드 {c_nav}·은행 {b_nav})를 "
        f"{rc:.1f}배·{rb:.1f}배 더 인용했습니다. 그 결과 4개 프로필에서 AI 1위가 실제 1위와 일치한 건 "
        f"카드 {hits['card']}/{n}·파킹통장 {hits['bank']}/{n}·통합 지갑 {hits['wallet']}/{n}"
        f"({hr['cellsTotal']}칸 중 {hr['cellsHit']}칸 = {hr['overall']}%)에 그쳤고, "
        f"평균 연 {won(loss['avg'])}(최대 {won(loss['max'])} · 합계 {won(loss['total'])})이 AI 오추천으로 빠져나갑니다."
    )
    gap_line = (
        f"과대평가 TOP 1: {over['name']} — AI {over['aiRank']}위 vs 4개 프로필 평균 실제 {over['avgRank']:.2f}위 ({signed_gap(over['gap'])}계단). "
        f"저평가 숨은 1위 TOP 1: {under['name']} — AI {under['aiRank']}위 vs 평균 실제 {under['avgRank']:.2f}위 "
        f"({signed_gap(under['gap'])}계단, 4개 프로필 중 {under['bestCount']}개에서 실제 1위)."
    )
    faq = [
        ("AI 1위 적중률 — 4개 프로필에서 AI 1위는 실제 1위와 몇 번 일치했나요?",
         f"카드 {hits['card']}/{n} · 파킹통장 {hits['bank']}/{n} · 통합 지갑 {hits['wallet']}/{n} — 4개 프로필 × 3칸 = {hr['cellsTotal']}칸 중 "
         f"{hr['cellsHit']}칸({hr['overall']}%)만 일치했습니다. 평균 연 {won(loss['avg'])}, 최대 연 {won(loss['max'])}이 AI 오추천 손실액입니다."),
        ("가장 과대평가된 상품과 가장 저평가된 숨은 1위는?",
         f"AI가 가장 과대평가한 상품은 {over['name']}(AI {over['aiRank']}위 → 평균 실제 {over['avgRank']:.2f}위, {signed_gap(over['gap'])}계단)이고, "
         f"가장 저평가한 숨은 1위는 {under['name']}(AI {under['aiRank']}위 → 평균 실제 {under['avgRank']:.2f}위, {signed_gap(under['gap'])}계단, "
         f"4개 프로필 중 {under['bestCount']}개에서 실제 1위)입니다. 12개 상품 평균 절대 갭이 AI 맹점 지수 {bs['overall']:.2f}계단입니다."),
        ("왜 AI 1위가 내 조건에서 순위가 바뀌나요?",
         f"GenRank citations API 실측에서 AI는 1위를 고를 때 공식 금융사(신용카드 {c_off}·은행 {b_off})보다 네이버 블로그·카페"
         f"(신용카드 {c_nav}·은행 {b_nav})를 {rc:.1f}배·{rb:.1f}배 더 인용했습니다. 여기에 공식 약관(확인일 {site.verified_on})의 "
         f"전월실적·한도·금리 구간을 내 소비·예치금에 대입하면 카드 {hits['card']}/{n}·파킹통장 {hits['bank']}/{n}에서 순위가 바뀝니다."),
    ]
    return {"hitLine": hit_line, "blindLine": blind_line, "combined": combined, "gapLine": gap_line, "faq": faq,
            "ratioCards": rc, "ratioBanks": rb,
            "cOff": c_off, "cNav": c_nav, "bOff": b_off, "bNav": b_nav}


def audit_slim_html(site: "Site", audit: dict, facts: dict, prefix: str = "") -> str:
    """v7/v10/v11: 홈 `.receipt` 바로 아래 초슬림 2줄 요약 박스 — 첫 화면 밀도는 v5처럼 가볍게.

    v10: `scripts/calc.py` `ai_audit()` 실측값을 그대로 적는다 — AI 1위 적중률(12칸 중 2칸)·
    AI 맹점 지수·과대평가/숨은 1위 TOP 1·4개 프로필 평균 연 손실(합계·최대).
    v11: 머리말에 신용카드·은행 카테고리 링크를 각각 달고, 2줄의 과대평가·숨은 1위 상품 이름을
    각 상품의 GenRank.com 브랜드 페이지로 인라인 링크한다(데이터 옆 항목별 링크).
    상세 4프로필 매트릭스·12개 상품 갭 표는 /bias/#ai-audit 로 분리한다.
    """
    n = audit["n"]
    hits, hr = audit["hits"], audit["hitRate"]
    over, under = audit["overrated"], audit["underrated"]
    loss = audit["loss"]
    line1 = (
        f"AI 1위 적중률: 카드 {hits['card']}/{n} · 파킹통장 {hits['bank']}/{n} · 통합 지갑 {hits['wallet']}/{n} "
        f"({hr['cellsTotal']}칸 중 {hr['cellsHit']}칸 = {hr['overall']}%) · AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단"
    )
    over_u = genrank_slug_url(site, over["slug"])
    under_u = genrank_slug_url(site, under["slug"])
    line2 = (
        f"{gr_name_link(over_u, over['name'])} {signed_gap(over['gap'])} 과대평가 · "
        f"{gr_name_link(under_u, under['name'])} {signed_gap(under['gap'])} 숨은 1위 · "
        f"평균 연 손실 {won(loss['avg'])} (합계 {won(loss['total'])} · 최대 {won(loss['max'])})"
    )
    src_url = genrank_category_url("services-financial-creditcards")
    bank_url = genrank_category_url("services-financial-banks")
    return f"""<div class="paper audit-slim" id="ai-audit" data-ai-audit>
  <div class="paper-head"><span><strong>AI 맹점 감사 영수증</strong> — 4개 프로필 × 12개 상품 공식 약관 실측</span><span>측정 주 {e(site.week)} · 출처: <a href="{e(src_url)}" target="_blank" rel="noopener">GenRank.com</a> <a href="{e(src_url)}" target="_blank" rel="noopener">신용카드</a> · <a href="{e(bank_url)}" target="_blank" rel="noopener">은행</a></span></div>
  <p class="audit-line audit-line--hit"><strong>{e(line1)}</strong></p>
  <p class="audit-line">{line2} → <a href="{prefix}bias/#ai-audit">상세 표 보기</a></p>
</div>"""


def bias_audit_section(site: "Site", audit: dict, facts: dict, prefix: str = "../") -> str:
    """/bias/ — 4개 프로필 상세 매트릭스 + 12개 상품 갭 표 + 방법론."""
    n = audit["n"]
    prof_rows = []
    for p in audit["profiles"]:
        ai_c_u = genrank_slug_url(site, p["aiCardSlug"])
        best_c_u = genrank_slug_url(site, p["bestCardSlug"])
        ai_b_u = genrank_slug_url(site, p["aiBankSlug"])
        best_b_u = genrank_slug_url(site, p["bestBankSlug"])
        prof_rows.append(
            "<tr>"
            f'<th scope="row">{e(p["label"])}<span class="cell-sub">{e(p["detail"])}</span></th>'
            f'<td>{gr_name_link(ai_c_u, p["aiCardName"])} ({won(p["aiCardNet"])}) → <strong>{gr_name_link(best_c_u, p["bestCardName"])}</strong> ({won(p["bestCardNet"])})'
            f'<span class="cell-sub">AI 1위 대비 {signed_won(p["cardDiff"])} · {"일치" if p["cardHit"] else "불일치"}</span></td>'
            f'<td>{gr_name_link(ai_b_u, p["aiBankName"])} ({won(p["aiBankNet"])}) → <strong>{gr_name_link(best_b_u, p["bestBankName"])}</strong> ({won(p["bestBankNet"])})'
            f'<span class="cell-sub">AI 1위 대비 {signed_won(p["bankDiff"])} · {"일치" if p["bankHit"] else "불일치"}</span></td>'
            f'<td class="num">{won(p["aiTotal"])}</td>'
            f'<td class="num">{won(p["bestTotal"])}</td>'
            f'<td class="num"><strong class="{delta_cls(p["totalDiff"])}">{signed_won(p["totalDiff"])}</strong></td>'
            f'<td>카드 {"일치" if p["cardHit"] else "불일치"} · 통장 {"일치" if p["bankHit"] else "불일치"} · 통합 {"일치" if p["walletHit"] else "불일치"}</td>'
            "</tr>"
        )
    short_labels = [AUDIT_PROFILE_SHORT.get(p["id"], p["label"]) for p in audit["profiles"]]
    over = audit["overrated"]
    under = audit["underrated"]
    prod_sorted = sorted(audit["products"], key=lambda x: (-x["gap"], x["aiRank"], x["slug"]))
    prod_rows = []
    for p in prod_sorted:
        if p["slug"] == over["slug"]:
            verdict = '<span class="tag tag--warn">과대평가 TOP 1</span>'
        elif p["slug"] == under["slug"]:
            verdict = '<span class="tag tag--best">숨은 1위 TOP 1</span>'
        elif p["gap"] > 0:
            verdict = "과대평가"
        elif p["gap"] < 0:
            verdict = "저평가"
        else:
            verdict = "일치"
        cells = "".join(f'<td class="num">{r}위</td>' for r in p["condRanks"])
        prod_url = genrank_slug_url(site, p["slug"])
        prod_rows.append(
            "<tr>"
            f'<td>{verdict}</td>'
            f'<td><a href="{prefix}brands/{e(p["slug"])}/">{e(p["name"])}</a>'
            f' <a class="small gr-inline" href="{e(prod_url)}" target="_blank" rel="noopener" title="GenRank.com에서 {e(p["name"])} 보기">GenRank.com</a>'
            f'<span class="cell-sub">{"신용카드" if p["kind"] == "card" else "은행·파킹통장"} · 4개 프로필 중 {p["bestCount"]}개에서 실제 1위</span></td>'
            f'<td class="num"><a href="{e(prod_url)}" target="_blank" rel="noopener" title="GenRank.com {e(p["name"])}">{p["aiRank"]}위</a></td>{cells}'
            f'<td class="num">{p["avgRank"]:.2f}위</td>'
            f'<td class="num"><strong>{signed_gap(p["gap"])}계단</strong></td>'
            f'<td class="num">{p["absGap"]:.2f}</td>'
            "</tr>"
        )
    head_cells = "".join(f"<th>{e(x)}</th>" for x in short_labels)
    definition = (
        f"AI 1위 적중률 = 4개 프로필 × 3칸(카드·파킹통장·통합 지갑) = {audit['hitRate']['cellsTotal']}칸 중 AI 1위가 실제 1위와 같은 칸 수 ÷ {audit['hitRate']['cellsTotal']}. "
        f"실측 카드 {audit['hits']['card']}/{n} · 파킹통장 {audit['hits']['bank']}/{n} · 통합 지갑 {audit['hits']['wallet']}/{n} = "
        f"{audit['hitRate']['cellsHit']}/{audit['hitRate']['cellsTotal']}칸({audit['hitRate']['overall']}%). "
        f"AI 맹점 지수 = 12개 상품 각각 |AI 순위 − 4개 프로필 평균 실제 순위|의 평균(계단). 0이면 완전 일치, 5가 최대. "
        f"실측 {audit['blindSpot']['overall']:.2f}계단(카드 {audit['blindSpot']['card']:.2f} · 은행 {audit['blindSpot']['bank']:.2f})."
    )
    c_cat = genrank_category_url("services-financial-creditcards")
    b_cat = genrank_category_url("services-financial-banks")
    return f"""<section class="section" id="ai-audit">
  <div class="wrap">
    <div class="section-head">
      <h2>AI 1위 적중 성적표 — 4개 생활 프로필 실측 &amp; 12개 상품 AI 맹점 갭</h2>
      <span class="src">공식 약관 확인일 {e(site.verified_on)} · 측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(c_cat)}" target="_blank" rel="noopener">GenRank.com 신용카드</a> · <a href="{e(b_cat)}" target="_blank" rel="noopener">은행</a></span>
    </div>
    <p class="audit-summary"><strong>{e(facts['hitLine'])}</strong> · {e(facts['blindLine'])}</p>
    <p class="audit-combined"><strong>한 줄 결론:</strong> {e(facts['combined'])}</p>
    <div class="paper">
      <div class="paper-head"><span>4개 생활 프로필 — AI 1위 vs 공식 약관 실제 1위 (카드·파킹통장·통합 지갑)</span><span>측정 주 {e(site.week)} · 약관 확인일 {e(site.verified_on)}</span></div>
      <div class="table-scroll">
      <table class="data-table audit-table audit-table--profiles">
        <thead><tr><th>생활 프로필</th><th>카드 — AI 1위 → 실제 1위</th><th>파킹통장 — AI 1위 → 실제 1위</th><th>AI 1위 조합 연 순이익</th><th>실제 1위 조합 연 순이익</th><th>연 손실액</th><th>적중 (카드·통장·통합)</th></tr></thead>
        <tbody>{''.join(prof_rows)}</tbody>
      </table>
      </div>
      <p class="audit-gap-line">{e(facts['gapLine'])}</p>
    </div>
    <div class="paper">
      <div class="paper-head"><span>12개 상품 — AI 순위 vs 4개 프로필 평균 실제 순위 갭</span><span>과대평가 순 정렬 · 갭 = 평균 실제 순위 − AI 순위</span></div>
      <div class="table-scroll">
      <table class="data-table audit-table audit-table--products">
        <thead><tr><th>판정</th><th>상품</th><th>AI 순위</th>{head_cells}<th>평균 실제 순위</th><th>갭 (평균 실제 − AI)</th><th>|갭|</th></tr></thead>
        <tbody>{''.join(prod_rows)}</tbody>
      </table>
      </div>
      <p class="small muted">갭이 양수(+)이면 AI 순위가 4개 프로필 평균 실제 순위보다 높아 <strong>AI 과대평가</strong>, 음수(−)이면 실제보다 낮아 <strong>AI 저평가</strong>입니다. 가장 과대평가된 상품은 {e(over['name'])}({signed_gap(over['gap'])}계단), 가장 저평가된 숨은 1위는 {e(under['name'])}({signed_gap(under['gap'])}계단 · 4개 프로필 중 {under['bestCount']}개 실제 1위)입니다.</p>
    </div>
    <dl class="ledger">
      <div class="row"><dt>정의</dt><dd>{e(definition)}</dd></div>
      <div class="row"><dt>계산 방식</dt><dd><code>scripts/calc.py</code>의 <code>ai_audit()</code>가 프로필별 <code>calc_cards()</code>·<code>calc_banks()</code> 결과(공식 약관 확인일 {e(site.verified_on)} · GenRank 측정 주 {e(site.week)})를 그대로 비교합니다. 프로필 입력값은 <a href="{prefix}#loss-receipt">표지 영수증</a>의 상황 칩 4종과 같습니다.</dd></div>
      <div class="row"><dt>한계</dt><dd>프로필 4종은 서로 다른 소비·예치 조건입니다 — 1 자차 출퇴근 직장인(월 120만·주유 30만·목돈 1,000만 12개월), 2 해외여행·직구 준비(월 100만·해외결제 50만·목돈 300만 6개월), 3 목돈 1,000만 원 파킹 대기(월 100만·주유 25만·목돈 1,000만 12개월), 4 사회초년생 첫 카드(월 50만·목돈 100만 12개월). 네 상황은 서로 다른 입력이고 결과도 모두 다릅니다 — 홈 '상황 4종 미리보기' 표에서 네 상황의 손익을 나란히 확인할 수 있고, 상황 칩을 누르면 같은 계산식으로 영수증이 그 상황의 값으로 바뀝니다. 결과는 입력한 가정에 따른 비교용 추정치라 실제 발급 조건에 따라 달라질 수 있습니다.</dd></div>
    </dl>
    {api_map_html(site, prefix)}
  </div>
</section>"""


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
        "bestCardSlug": best_c["slug"], "bestBankSlug": best_b["slug"], "bestCardOfficialUrl": best_c["official_url"], "bestCardOfficialLabel": best_c["official_url_label"],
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


# ────────────────────────────── v8: .ics 알림 · 데이터 출처 캡션 ──────────────────────────────

def _ics_escape(text: str) -> str:
    """RFC 5545 TEXT 이스케이프 (\\ ; , 줄바꿈)."""
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n"))


def _ics_fold(line: str) -> str:
    """RFC 5545 75바이트 줄 접기 — UTF-8 문자 경계를 지켜 이어지는 줄은 공백으로 시작한다."""
    if len(line.encode("utf-8")) <= 75:
        return line
    parts: list[str] = []
    buf: list[str] = []
    size = 0
    limit = 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            parts.append("".join(buf))
            buf, size, limit = [], 0, 74
        buf.append(ch)
        size += n
    if buf:
        parts.append("".join(buf))
    return "\r\n ".join(parts)


def ics_text(site: "Site") -> str:
    """v8: 홈 `알림 일정(.ics) 내려받기`가 내려받는 캘린더 파일 (프로모션 종료 D-day + 매주 월요일 09:00 점검)."""
    base_date = date.fromisoformat(BUILD_DATE)
    promo = date.fromisoformat(PROMO_END)
    promo_end = promo + timedelta(days=1)
    days_ahead = (7 - base_date.weekday()) % 7 or 7  # 다음 월요일 (2026-12-23 수 → 2026-12-28 월)
    next_monday = base_date + timedelta(days=days_ahead)
    dtstamp = base_date.strftime("%Y%m%d") + "T000000Z"
    site_url = SITE_URL + "/"
    promo_desc = (
        "신한카드 SOL트래블 체크 해외 특화 가맹점 5%·해외 대중교통 1% 프로모션이 "
        f"{PROMO_END} 종료 예정입니다. GenRank 측정 주 {site.week} 기준 계산에서 제외 안내를 확인하세요. "
        f"근거: {site_url}#loss-receipt · {site_url}brands/shinhan-sol-travel-check/"
    )
    weekly_desc = (
        f"매주 월요일 GenRank 새 측정 주가 갱신됩니다(현재 측정 주 {site.week}). "
        f"즐겨찾기한 내 조건 주소로 다시 열어 AI 1위와 내 조건 1위를 재검산하세요. {site_url}"
    )
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        "PRODID:-//AI 오추천 손실액 영수증 c_15//GenRank Contest 2027//KO",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "X-WR-CALNAME:" + _ics_escape("AI 1위 영수증 알림 (GenRank c_15)"),
        "BEGIN:VEVENT",
        f"UID:genrank-c15-promo-end-{PROMO_END.replace('-', '')}@ai-rank-receipt",
        f"DTSTAMP:{dtstamp}",
        "DTSTART;VALUE=DATE:" + promo.strftime("%Y%m%d"),
        "DTEND;VALUE=DATE:" + promo_end.strftime("%Y%m%d"),
        "SUMMARY:" + _ics_escape(f"프로모션 종료 — 신한카드 SOL트래블 체크 (GenRank c_15, {PROMO_END})"),
        "DESCRIPTION:" + _ics_escape(promo_desc),
        "URL:" + site_url,
        "BEGIN:VALARM", "ACTION:DISPLAY",
        "DESCRIPTION:" + _ics_escape("내일 프로모션 종료 — AI 1위 영수증에서 다시 검산하세요"),
        "TRIGGER:-P1D", "END:VALARM", "END:VEVENT",
        "BEGIN:VEVENT",
        "UID:genrank-c15-weekly-check@ai-rank-receipt",
        f"DTSTAMP:{dtstamp}",
        "DTSTART:" + next_monday.strftime("%Y%m%d") + "T000000Z",
        "DTEND:" + next_monday.strftime("%Y%m%d") + "T003000Z",
        "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270111T145959Z",
        "SUMMARY:" + _ics_escape("GenRank 새 측정 주 점검 — AI 1위 영수증 재검산"),
        "DESCRIPTION:" + _ics_escape(weekly_desc),
        "URL:" + site_url,
        "BEGIN:VALARM", "ACTION:DISPLAY",
        "DESCRIPTION:" + _ics_escape("GenRank 새 측정 주 — 내 조건으로 AI 1위를 다시 검산하세요"),
        "TRIGGER:PT0M", "END:VALARM", "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(_ics_fold(ln) for ln in lines) + "\r\n"


def api_map_html(site: "Site", prefix: str = "") -> str:
    """v8/v11: 데이터 출처 분리 캡션 — GenRank API v2 응답 스냅샷 vs 공식 약관 확인표.

    어떤 수치가 API 응답에서 나오는지 텍스트만으로 확인할 수 있도록
    실제 필드 경로와 화면 지표를 1:1로 적고, v11에서 각 카테고리·에디션 공개 페이지로
    바로 누를 수 있는 GenRank.com 링크와 딥링크 매핑 표 링크를 붙였다.
    """
    cc = site.category("services-financial-creditcards")
    bb = site.category("services-financial-banks")
    cq = len([q for q in cc["questions"] if q.get("status") in ("active", None)])
    bq = len([q for q in bb["questions"] if q.get("status") in ("active", None)])
    n_domains = len(site.cite["services-financial-creditcards"]["rows"])
    fetched = site.snapshot["meta"].get("fetched_at", "")[:10]
    c_cat = genrank_category_url("services-financial-creditcards")
    b_cat = genrank_category_url("services-financial-banks")
    c_ed = genrank_edition_url("services-financial-creditcards", site.week)
    b_ed = genrank_edition_url("services-financial-banks", site.week)
    return (
        '<div class="api-map small" data-api-map>'
        '<p class="api-map-title"><strong>데이터 출처 분리 — GenRank API v2 응답 스냅샷(<code>data/genrank_snapshot.json</code>) vs 공식 약관 확인표(<code>data/terms_official.json</code>, 확인일 '
        f'{e(site.verified_on)})</strong></p>'
        '<ol class="api-map-list">'
        f'<li><strong>GenRank API v2 응답</strong> (수집 {e(fetched)} · 측정 주 <code>week_start {e(site.week)}</code> / <code>previous_week {e(site.prev_week)}</code>): '
        '<code>categories[slug].rankings.rankings[].rank·score·previous_rank</code> → AI 1위·Top 6 순위·점수·전주 순위 '
        '(주간 변동의 전주 점수는 <code>data/prev_week_scores.json</code> · 2026-51 에디션 공개 페이지) · '
        f'<code>.rankings.total</code> → 전체 브랜드 수(신용카드 {cc["total"]} · 은행 {bb["total"]}) · '
        f'<code>.questions.questions[].slug·text·rank.score·status</code> → AI가 실제로 받은 질문(신용카드 {cq}개 · 은행 {bq}개)과 GenRank 질문 링크 · '
        f'<code>.citations.domains[].domain·responses·urls[]</code> → 공식 금융사 vs 네이버 블로그·카페 인용 비율(2.0배·2.1배) · 상위 {n_domains}개 도메인 표 · 인용 원문 링크 · '
        '<code>runs.runs[].week_start·status·questions_total</code> → 측정 주 목록. '
        f'<strong>GenRank.com 공개 페이지:</strong> {ext_link(c_cat, "신용카드 순위")} · {ext_link(b_cat, "은행 순위")}'
        + (f' · {ext_link(c_ed, f"{site.edition} 신용카드 에디션")}' if c_ed else '')
        + (f' · {ext_link(b_ed, f"{site.edition} 은행 에디션")}' if b_ed else '') + '.</li>'
        f'<li><strong>공식 약관 확인표</strong> (<code>meta.verified_on {e(site.verified_on)}</code>): '
        '연회비·전월실적·할인 한도·기본/우대금리·보관 한도·<code>meta.tax_rate 0.154</code> → '
        '<code>scripts/calc.py</code>가 카드 연 순혜택·파킹통장 세후 이자·12개월 누적 순이익 곡선·갈아타기 손익분기점을 계산하고, '
        'API의 AI 순위와 비교해 <strong>AI 1위 적중률·AI 맹점 지수</strong>를 산출합니다.</li>'
        '</ol>'
        '<p class="api-map-paths"><strong>호출하는 GenRank.com API v2 경로 (7개):</strong> '
        '<code>GET /api/v2/runs</code> · '
        '<code>GET /api/v2/categories/services-financial-creditcards/rankings</code> · '
        '<code>GET /api/v2/categories/services-financial-creditcards/questions</code> · '
        '<code>GET /api/v2/categories/services-financial-creditcards/citations</code> · '
        '<code>GET /api/v2/categories/services-financial-banks/rankings</code> · '
        '<code>GET /api/v2/categories/services-financial-banks/questions</code> · '
        '<code>GET /api/v2/categories/services-financial-banks/citations</code>'
        ' (수집 스크립트 <code>scripts/fetch_genrank.py</code> · <code>language=ko</code> · 요청 주소는 <code>https://www.genrank.com/api/v2</code>).</p>'
        '<p class="api-map-foot">요약: <strong>순위·점수·질문·인용·측정 주는 GenRank API v2 응답</strong>에서, <strong>금액 계산 숫자는 공식 약관</strong>에서 옵니다 — 두 파일을 합친 결과가 위 지표입니다. '
        f'대응 공개 페이지 전체 표: <a href="{prefix}bias/#genrank-links">GenRank.com 딥링크 매핑</a>.</p>'
        '</div>'
    )


def genrank_links_table_html(site: "Site", prefix: str = "") -> str:
    """v11: GenRank API v2 엔드포인트 ↔ GenRank.com 공개 페이지 딥링크 매핑 표.

    데이터 블록마다 어느 API 경로에서 왔고 공개 페이지로 어디까지 바로 갈 수 있는지
    한 표로 보여 준다(/bias/ 상단). 모든 URL 은 실제 GenRank.com 공개 주소다.
    """
    ck, bk = "services-financial-creditcards", "services-financial-banks"
    cc = site.category(ck)
    bb = site.category(bk)
    c_cat, b_cat = genrank_category_url(ck), genrank_category_url(bk)
    c_ed, b_ed = genrank_edition_url(ck, site.week) or c_cat, genrank_edition_url(bk, site.week) or b_cat
    c_prev, b_prev = genrank_edition_url(ck, site.prev_week) or c_cat, genrank_edition_url(bk, site.prev_week) or b_cat
    c_qs = sorted([q for q in cc["questions"] if q.get("status") in ("active", None)],
                  key=lambda q: -((q.get("rank") or {}).get("score") or 0))
    b_qs = sorted([q for q in bb["questions"] if q.get("status") in ("active", None)],
                  key=lambda q: -((q.get("rank") or {}).get("score") or 0))
    brand_links = []
    for it in site.cards + site.banks:
        brand_links.append(
            f'<a href="{e(it["genrank_url"])}" target="_blank" rel="noopener">{e(it["display_name"])} {it["rank"]}위({it["score"]:.1f})</a>'
        )
    def q_cell(qs: list[dict]) -> str:
        if not qs:
            return "—"
        q = qs[0]
        more = f' <span class="small muted">외 {len(qs) - 1}개</span>' if len(qs) > 1 else ""
        return f'<a href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">{e(q["text"])}</a>{more}'
    rows = [
        ("신용카드 순위 Top 6 · 12개 상품", 
         "GET /api/v2/categories/services-financial-creditcards/rankings?language=ko&amp;limit=20",
         f'{ext_link(c_cat, "신용카드 순위")} · {ext_link(c_ed, f"{site.edition} 신용카드 에디션")}',
         f"홈 `.receipt`·Top 6 · /card/ · /brands/ 6개"),
        ("신용카드 질문 {n}개".replace("{n}", str(len(c_qs))),
         "GET /api/v2/categories/services-financial-creditcards/questions?language=ko&amp;limit=20",
         f'{q_cell(c_qs)} <span class="small muted">질문별 /ko-kr/q/{{slug}}</span>',
         "홈 #questions · /bias/#question-analysis"),
        ("신용카드 인용 도메인 20개",
         "GET /api/v2/categories/services-financial-creditcards/citations?language=ko&amp;limit=20&amp;urls=3",
         f'{ext_link(c_ed, f"{site.edition} 신용카드 에디션")} · {ext_link(c_cat, "신용카드 순위")}',
         "홈 #citation-trace · #citations · /bias/#domains"),
        ("은행·뱅킹 순위 Top 6 · 6개 상품",
         "GET /api/v2/categories/services-financial-banks/rankings?language=ko&amp;limit=20",
         f'{ext_link(b_cat, "은행 및 뱅킹 순위")} · {ext_link(b_ed, f"{site.edition} 은행 에디션")}',
         "홈 Top 6 · /bank/ · /brands/ 6개"),
        (f"은행·뱅킹 질문 {len(b_qs)}개",
         "GET /api/v2/categories/services-financial-banks/questions?language=ko&amp;limit=20",
         f'{q_cell(b_qs)} <span class="small muted">질문별 /ko-kr/q/{{slug}}</span>',
         "홈 #questions · /bias/#question-analysis"),
        ("은행·뱅킹 인용 도메인 20개",
         "GET /api/v2/categories/services-financial-banks/citations?language=ko&amp;limit=20&amp;urls=3",
         f'{ext_link(b_ed, f"{site.edition} 은행 에디션")} · {ext_link(b_cat, "은행 및 뱅킹 순위")}',
         "홈 #citations · /bias/#domains"),
        ("측정 주 목록 · 전주 대비 변화",
         "GET /api/v2/runs?language=ko",
         f'{ext_link(c_prev, f"{site.prev_edition} 신용카드 에디션(전주)")} · {ext_link(b_prev, f"{site.prev_edition} 은행 에디션(전주)")}',
         "홈 최상단 이번 주 변동 · /bias/#weekly-change"),
    ]
    trs = "".join(
        f'<tr><td><strong>{e(block)}</strong></td><td class="url-cell"><code>{path}</code></td>'
        f'<td>{links}</td><td class="num">{e(site.week)}<span class="cell-sub">{e(site.edition)} 에디션</span></td>'
        f'<td class="small">{where}</td></tr>'
        for block, path, links, where in rows
    )
    return f"""<div class="paper" data-genrank-links>
  <div class="paper-head"><span>GenRank.com 딥링크 매핑 — API v2 엔드포인트 ↔ 공개 페이지</span><span>측정 주 {e(site.week)} · {e(site.edition)} 에디션 · 출처: GenRank.com</span></div>
  <div class="table-scroll">
    <table class="data-table links-table">
      <thead><tr><th>데이터 블록</th><th>GenRank API v2 엔드포인트 (Base https://www.genrank.com/api/v2)</th><th>대응 공개 페이지 (GenRank.com 직접 링크)</th><th>측정 주</th><th>화면 위치</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
  </div>
  <p class="small muted"><strong>브랜드 12개 개별 공개 페이지</strong> (각 상품 순위·점수 옆 링크와 같은 주소): {len(brand_links)}개 — <span class="gr-link-list">{' · '.join(brand_links)}</span></p>
  <p class="small muted">질문 {len(c_qs) + len(b_qs)}개는 각각 <code>https://www.genrank.com/ko-kr/q/{{slug}}</code> 공개 페이지가 있고, 홈 #questions·/bias/#question-analysis 표에서 질문마다 링크합니다. 인용 도메인 40행은 /bias/#domains 표에서 행마다 {e(site.week)} 에디션 출처 링크를 답니다.</p>
</div>"""


def scenario_matrix_html(site: "Site") -> str:
    """v12: 상황 4종 미리보기 표 — 조건을 바꾸면 결과가 어떻게 바뀌는지 첫 HTML에서 바로 확인.

    빌드 시 scripts/calc.py 로 네 상황을 모두 미리 계산해 정적으로 적는다.
    (첫 화면의 상황 칩을 누르면 같은 계산식으로 영수증·곡선·손익분기점이 다시 계산된다.)
    네 상황은 서로 다른 입력이고 결과 숫자도 모두 다르다.
    """
    rows = []
    for i, sc in enumerate(MINI_SCENARIOS):
        w = wallet_view(site, sc)
        card, bank = sc["card"], sc["bank"]
        inp_parts = [f"월 {card['total'] / 10000:g}만원"]
        for key, label in (("fuel", "주유"), ("overseas", "해외결제"), ("mart", "마트"), ("utility", "공과금"), ("convenience", "편의점")):
            if card.get(key, 0) > 0:
                inp_parts.append(f"{label} {card[key] / 10000:g}만")
        inp_parts.append(f"목돈 {_short_man(bank['principal'])}원 {bank['months']}개월")
        cur = ' class="is-current"' if i == 0 else ""
        default_tag = '<span class="tag tag--best">기본</span> ' if i == 0 else ""
        rows.append(
            f'<tr data-scenario-row="{e(sc["id"])}"{cur}>'
            f'<th scope="row">{default_tag}{e(sc["label"])}<span class="cell-sub">{e(sc["detail"])}</span></th>'
            f'<td class="small">{e(" · ".join(inp_parts))}</td>'
            f'<td class="num">{won(w["aiTotal"])}</td>'
            f'<td class="num">{won(w["bestTotal"])}</td>'
            f'<td class="num"><strong class="{delta_cls(w["totalDiff"])}">{signed_won(w["totalDiff"])}</strong></td>'
            f'<td><a href="?scenario={e(sc["id"])}">이 상황으로 열기</a></td>'
            "</tr>"
        )
    diffs = [wallet_view(site, sc)["totalDiff"] for sc in MINI_SCENARIOS]
    return (
        '<div class="paper scenario-matrix" data-scenario-matrix>'
        f'<div class="paper-head"><span>상황 4종 미리보기 — 조건을 바꾸면 결과가 이렇게 바뀝니다 (같은 계산식 · 측정 주 {e(site.week)})</span>'
        f'<span>출처: <a href="{e(genrank_category_url("services-financial-creditcards"))}" target="_blank" rel="noopener">GenRank.com</a> · 공식 약관 {e(site.verified_on)}</span></div>'
        '<div class="table-scroll"><table class="data-table scenario-table">'
        '<thead><tr><th>상황</th><th>입력 조건</th><th>AI 1위 조합 연 순이익</th><th>내 조건 1위 조합 연 순이익</th><th>차이 (연)</th><th>열기</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        f'<p class="small muted">네 상황의 차이는 각각 {signed_won(diffs[0])} · {signed_won(diffs[1])} · {signed_won(diffs[2])} · {signed_won(diffs[3])}로 모두 다릅니다. '
        '이 표는 빌드 시 <code>scripts/calc.py</code>로 네 상황을 미리 계산해 둔 결과이고, 첫 화면 영수증의 상황 칩을 누르거나 위 <strong>이 상황으로 열기</strong> 링크(<code>?scenario=</code>)로 열면 '
        '영수증 금액·12개월 곡선·갈아타기 손익분기점이 그 상황의 값으로 즉시 바뀝니다.</p>'
        '</div>'
    )


def states_section_html(site: "Site") -> str:
    """v12/v13: 예외 상태 3종(빈 결과 · 느린 응답 · API 오류)을 화면에서 각각 다르게 안내한다는 근거 블록.

    v13: 실제 렌더링 캡처 3장(docs/screenshots/state_empty.png · state_slow.png · state_error.png)을
    dist/assets/shots/state-*.png 로 넣어 표 바로 아래에 붙인다.
    """
    shots = [
        ("assets/shots/state-empty.png", "390", "844", "빈 결과 상태 (?empty=1 · 모바일 390×844 실캡처)",
         "빈 결과 — 월 소비 0원 · 예치금 0원 패널과 기본 시나리오로 채우기 버튼"),
        ("assets/shots/state-slow.png", "390", "844", "느린 응답 상태 (?slow=1 · 모바일 390×844 실캡처)",
         "느린 응답 — 계산 스크립트 응답이 3초 이상 지연되고 있습니다 배너와 다시 시도 버튼"),
        ("assets/shots/state-error.png", "390", "844", "API 오류 상태 (?error=1 · 모바일 390×844 실캡처)",
         "API 오류 — 계산 데이터를 불러오지 못했습니다 (HTTP 503) 배너와 다시 시도 버튼"),
    ]
    state_figs = "".join(
        f'<figure data-state-shot="{name}"><img loading="lazy" src="{src}" width="{w}" height="{h}" alt="{e(alt)}" decoding="async">'
        f'<figcaption>{e(cap)}</figcaption></figure>'
        for src, w, h, cap, alt in shots
        for name in (src.rsplit("/", 1)[-1].replace("state-", "").replace(".png", ""),)
    )
    repo = "https://github.com/chosun8do40-sudo/ai-rank-receipt"
    return f"""<section class="section" id="states">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>예외 상태 3종 — 빈 결과 · 느린 응답 · API 오류를 각각 다르게 안내합니다</h2>
      <span class="src">직접 열어 확인: <a href="?empty=1">?empty=1</a> · <a href="?slow=1">?slow=1</a> · <a href="?error=1">?error=1</a></span>
    </div>
    <div class="paper" data-states>
      <div class="paper-head"><span>상태별 안내 문구와 이어지는 동작</span><span>측정 주 {e(site.week)} · 출처: GenRank.com</span></div>
      <div class="table-scroll">
      <table class="data-table states-table">
        <thead><tr><th>상태</th><th>언제</th><th>화면에 보이는 안내</th><th>이어지는 동작</th><th>데모 주소</th></tr></thead>
        <tbody>
          <tr data-state="empty"><th scope="row"><span class="tag tag--warn">빈 결과</span></th><td>월 소비 0원 · 예치금 0원처럼 계산할 금액이 없을 때</td><td>“빈 결과 — 월 소비 0원 · 예치금 0원” 패널: 월 소비와 예치금이 모두 0원이면 카드 혜택·예치 이자는 0원이고 연회비 차이만 남습니다</td><td><strong>기본 시나리오로 채우기</strong> 버튼 한 번으로 복원</td><td><a href="?empty=1">?empty=1</a></td></tr>
          <tr data-state="slow"><th scope="row"><span class="tag tag--warn">느린 응답</span></th><td>계산 스크립트 응답이 3초 넘게 걸릴 때</td><td>“느린 응답 — 계산 스크립트 응답이 3초 이상 지연되고 있습니다. 네트워크 상태를 확인하고 다시 시도해 주세요.” 배너</td><td>지연이 끝나면 <strong>자동으로 다시 계산</strong>해 배너를 내림(?slow=1 데모는 3.6초)</td><td><a href="?slow=1">?slow=1</a></td></tr>
          <tr data-state="error"><th scope="row"><span class="tag tag--warn">API 오류</span></th><td>GenRank API 오류(429·5xx) · JSON 파싱 실패 · 스크립트 차단</td><td>“API 오류 — 계산 데이터를 불러오지 못했습니다” 배너 + 원인 문구</td><td><strong>다시 시도</strong> 버튼(새로고침). 빌드 시 수집 스크립트는 기존 스냅샷을 보존</td><td><a href="?error=1">?error=1</a></td></tr>
        </tbody>
      </table>
      </div>
      <p class="small muted">세 상태는 서로 다른 <code>data-out</code> 요소로 분리되어 있습니다 — 빈 결과 <code>data-out="scEmpty"</code> · 느린 응답 <code>data-out="loadErr"</code>(지연 문구) · API 오류 <code>data-out="loadErr"</code>(오류 문구 + <code>data-act="retry"</code> 다시 시도).</p>
      <div class="shot-grid state-shot-grid" data-state-shots>{state_figs}</div>
      <p class="small muted">위 3장은 Playwright Chromium(390×844, 2배율)으로 ?empty=1 · ?slow=1 · ?error=1 를 실제 렌더링해 찍은 원본 (<a href="{repo}/tree/main/docs/screenshots" target="_blank" rel="noopener">docs/screenshots/</a> — docs/screenshots/state_empty.png · docs/screenshots/state_slow.png · docs/screenshots/state_error.png) 에서 만든 축소본입니다.</p>
    </div>
  </div>
</section>"""


def design_rules_section(site: "Site", bar_top_note: str = "") -> str:
    """v12/v13: 꾸밈 규칙(디자인 규칙)과 화면 자료를 첫 HTML 텍스트로 보여 주는 섹션.

    v13: 390×844 모바일 뷰포트 실캡처(첫 화면·영수증 결과·예외 상태 3종·/bias/)를
    assets/shots/ 에 새로 넣고 data-screens 그리드에 붙인다.
    """
    shots = [
        ("assets/shots/home-fold-desktop.png", "640", "450", "홈 첫 화면 · 데스크톱 1280×900",
         "머리글 한 줄, AI 맹점 감사 영수증 — 한 줄 결론 185,846원, 4개 상황 칩, 손실 영수증, 지금 할 일 3단계"),
        ("assets/shots/home-fold-mobile.png", "390", "844", "홈 첫 화면 · 모바일 390×844 (실제 뷰포트)",
         "머리글 101px 뒤 바로 한 줄 결론·4개 상황 칩·손실 영수증·AI 맹점 감사 영수증 — 844px 첫 화면 안"),
        ("assets/shots/mobile-receipt.png", "390", "844", "영수증 결과 · 모바일 390×844 (?scenario=travel 전환 후)",
         "상황 칩을 누르면 손익 금액·조합이 바뀐 손실 영수증 결과"),
        ("assets/shots/state-empty.png", "390", "844", "예외 상태 · 빈 결과 (?empty=1 · 모바일 390×844)",
         "빈 결과 — 월 소비 0원 · 예치금 0원 패널과 기본 시나리오로 채우기 버튼"),
        ("assets/shots/state-slow.png", "390", "844", "예외 상태 · 느린 응답 (?slow=1 · 모바일 390×844)",
         "느린 응답 — 3초 타임아웃 배너와 다시 시도 버튼"),
        ("assets/shots/state-error.png", "390", "844", "예외 상태 · API 오류 (?error=1 · 모바일 390×844)",
         "API 오류 — HTTP 503 배너와 다시 시도 버튼"),
        ("assets/shots/bias-fold-mobile.png", "390", "844", "근거 데이터 /bias/ · 모바일 390×844",
         "AI 1위 적중 성적표·AI 맹점 갭 표·인용 편향 역추적 (모바일)"),
        ("assets/shots/card-fold-desktop.png", "640", "450", "카드 검산 · 데스크톱 1280×900", "월 소비 항목 입력과 카드 6종 연 순혜택 영수증"),
        ("assets/shots/bank-fold-desktop.png", "640", "450", "은행 검산 · 데스크톱 1280×900", "예치금 입력과 파킹통장 6종 세후 이자 영수증"),
        ("assets/shots/bias-fold-desktop.png", "640", "450", "근거 데이터 /bias/ · 데스크톱 1280×900", "AI 1위 적중 성적표·인용 편향 역추적·딥링크 매핑 표"),
    ]
    shot_figs = "".join(
        f'<figure><img loading="lazy" src="{src}" width="{w}" height="{h}" alt="{e(alt)}" decoding="async">'
        f'<figcaption>{e(cap)}</figcaption></figure>'
        for src, w, h, cap, alt in shots
    )
    return f"""<section class="section" id="design-rules">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>꾸밈 규칙 — 색·글꼴·여백·모바일 배치를 이렇게 정했습니다</h2>
      <span class="src">실측 {e(BUILD_DATE)} · getComputedStyle 26행 · 37페이지 × 2뷰포트 74회 렌더링 감사 · <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/design-notes.md" target="_blank" rel="noopener"><code>docs/design-notes.md</code></a></span>
    </div>
    <div class="paper" data-design-rules>
      <div class="paper-head"><span>팔레트·타이포그래피·여백·모서리 — 종이와 잉크 두 색으로 신호를 세운다 (WCAG 명암비 포함)</span><span>CSS 변수 실값 그대로 · 출처: GenRank.com</span></div>
      <ul class="swatches">
        <li><span class="sw" style="background:#FAF9F6"></span><strong>종이 #FAF9F6</strong><span class="small muted">페이지 바탕</span></li>
        <li><span class="sw" style="background:#1C1917"></span><strong>잉크 #1C1917</strong><span class="small muted">제목·본문·원장 숫자 · 명암비 16.61:1 (AAA)</span></li>
        <li><span class="sw" style="background:#134E4A"></span><strong>딥포레스트 #134E4A</strong><span class="small muted">1위·긍정 · 명암비 9.00:1 (AAA)</span></li>
        <li><span class="sw" style="background:#9F1239"></span><strong>버건디 #9F1239</strong><span class="small muted">손실액·주의 · 명암비 7.61:1 (AAA)</span></li>
      </ul>
      <div class="table-scroll">
      <table class="data-table rules-table">
        <thead><tr><th>규칙</th><th>값 (static/style.css 실값)</th><th>실측</th></tr></thead>
        <tbody>
          <tr><th scope="row">글꼴 계층</th><td>본문 16px / 줄간격 1.62 · 제목 <code>clamp(28px, 4vw, 44px)</code> / 800 · 캡션 12.5px 모노 · 숫자 <code>tabular-nums</code></td><td>1280px h1 44px/800 · 390px h1 28px/800</td></tr>
          <tr><th scope="row">모서리·선</th><td><code>border-radius: 0px</code> 각진 종이 영수증 · 1px 실선 #1C1917 · 1px 점선 #D6D3D1 · 3px 왼쪽 강조선 · 그림자 없음</td><td>전 요소 0px</td></tr>
          <tr><th scope="row">폭·여백</th><td>최대 1120px · 읽기 단락 860px · 좌우 패딩 <code>clamp(16px, 4vw, 40px)</code> · 영수증 패딩 34px → 모바일 18px 14px · 섹션 상단 <code>clamp(40px, 6vw, 68px)</code></td><td>390px 좌우 16px</td></tr>
          <tr><th scope="row">모바일 390px 배치</th><td>머리글 한 줄 + 메뉴 한 줄 · 1열 배치 · 터치 타깃 최소 높이 44px · 가로 넘침 0px · 브레이크포인트 900 / 720 / 420px + <code>clamp()</code> 유동 크기</td><td>37페이지 × 2뷰포트 74회 감사 넘침 0px · 콘솔 오류 0건</td></tr>
          <tr><th scope="row">첫 화면</th><td>머리글 다음 바로 한 줄 결론(h1) → 4개 상황 칩 → 손실 영수증 원장 → AI 맹점 감사 영수증 → 지금 할 일 3단계. 긴 설명·조건 요약·이번 주 변동 배너·곡선은 아래로 내렸습니다</td><td>{e(bar_top_note or "1280×900 첫 화면 안(bar top &lt; 900px)")}</td></tr>
          <tr><th scope="row">인쇄 <code>@media print</code></th><td>머리글·바닥글을 숨기고 AI 1위와 내 1위를 나란히 놓은 비교 영수증 1장만 출력</td><td>인쇄 5페이지</td></tr>
          <tr><th scope="row">쓰지 않는 것</th><td>보라·파랑 그라데이션, 그림자, 반투명 유리 효과, 이모지 아이콘, 색 띠를 두른 카드, 숫자 박스 격자</td><td>빌드마다 자동 검사(<code>tests/site_check.py</code>)</td></tr>
        </tbody>
      </table>
      </div>
      <p class="small muted">같은 값의 전체 getComputedStyle 실측표(13요소 × 2뷰포트 = 26행)는 <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/style-measurements.md" target="_blank" rel="noopener"><code>docs/style-measurements.md</code></a>, 레이아웃 감사 원본은 <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/design-audit.json" target="_blank" rel="noopener"><code>docs/design-audit.json</code></a>에 있습니다.</p>
    </div>
    <div class="paper" data-screens>
      <div class="paper-head"><span>화면 자료 — 실제 렌더링 캡처 (데스크톱 1280×900 · 모바일 390×844 뷰포트)</span><span>Playwright Chromium 실캡처 · docs/screenshots/ 23장</span></div>
      <div class="shot-grid">{shot_figs}</div>
      <p class="small muted">전체 23장 목록: <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/tree/main/docs/screenshots" target="_blank" rel="noopener">docs/screenshots/</a> (home·home-fold·mobile-receipt·state_empty·state_slow·state_error·bias·bias-mobile-fold·card·bank·switch·cond-save·citation-trace·citations·questions) · 라이브 주소 74종(37페이지 + og:image 37장) HTTP 200 실측표: <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/route-map.md" target="_blank" rel="noopener"><code>docs/route-map.md</code></a></p>
    </div>
  </div>
</section>"""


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

    # ── 이번 주 변동 배너 데이터 (2026-51 → 2026-52) ──
    wk_cards = weekly_changes(site, "services-financial-creditcards")
    wk_banks = weekly_changes(site, "services-financial-banks")
    bank_top_rev = next((rv for rv in wk_banks["reversals"] if rv["up_rank_cur"] == 1), None)
    card_top_rev = wk_cards["reversals"][0] if wk_cards["reversals"] else None
    bank_swing = (
        (bank_top_rev["down_score_prev"] - bank_top_rev["up_score_prev"])
        + (bank_top_rev["up_score_cur"] - bank_top_rev["down_score_cur"])
    ) if bank_top_rev else 0.0
    try:
        promo_days = (date.fromisoformat(PROMO_END) - date.fromisoformat(BUILD_DATE)).days
    except ValueError:
        promo_days = 0
    promo_dday = f"D-{promo_days}" if promo_days > 0 else ("D-DAY" if promo_days == 0 else "종료")
    try:
        _bd = date.fromisoformat(BUILD_DATE)
        _next_mon = _bd + timedelta(days=((7 - _bd.weekday()) % 7 or 7))
        next_update_txt = f"{_next_mon.isoformat()} (월) 09:00 KST"
        next_update_short = f"{_next_mon.strftime('%m/%d')}(월) 09:00 KST"
    except ValueError:
        next_update_txt = "매주 월요일 09:00 KST"
        next_update_short = "매주 월요일 09:00 KST"
    week_items = []
    if bank_top_rev:
        week_items.append(
            f'<span class="tag tag--warn">은행 1위 역전</span> '
            f'{e(bank_top_rev["up"])} ▲1 ↔ {e(bank_top_rev["down"])} ▼1 <strong>{bank_swing:.1f}점 스윙</strong>'
        )
    if card_top_rev:
        rv = card_top_rev
        week_items.append(
            f'<span class="tag tag--ai1">{e(rv["note"])}</span> '
            f'<strong>{e(rv["up"])} ▲1</strong>'
        )
    week_items.append(
        f'<span class="tag tag--warn">프로모션 {e(promo_dday)}</span> '
        f'<strong>{e(PROMO_END)} 종료 예정</strong> · '
        f'<a href="brands/shinhan-sol-travel-check/">계산 제외 안내</a>'
    )
    week_banner = f"""<section class="week-banner" aria-label="이번 주 변동 — {e(site.prev_edition)} → {e(site.edition)}">
  <div class="wrap narrow">
    <p class="week-line"><strong>이번 주 변동</strong> {e(site.prev_edition)} → {e(site.edition)} · {' · '.join(week_items)} · {ext_link(genrank_edition_url('services-financial-creditcards', site.week), f'GenRank {site.edition} 신용카드 에디션')} · {ext_link(genrank_edition_url('services-financial-banks', site.week), '은행 에디션')} · <a href="bias/#weekly-change">근거 →</a></p>
  </div>
</section>"""

    # ── 단일 핵심 결론 영수증 (홈 히어로 바로 아래) — 지금 할 일 3단계·입력값 요약·주간 변화 ──
    w0 = wallet_view(site, MINI_SCENARIOS[0])
    sw0 = calc.switch_plan(MINI_SCENARIOS[0]["card"], MINI_SCENARIOS[0]["bank"], None, None, site.cards, site.banks)
    audit = calc.ai_audit(site.cards, site.banks, MINI_SCENARIOS)
    audit_f = audit_facts(site, audit, c_cite, b_cite)
    audit_html = audit_slim_html(site, audit, audit_f, "")
    faq_html = "".join(
        f'<div class="faq-item"><h3>{e(q)}</h3><p>{e(a)}</p></div>' for q, a in audit_f["faq"]
    )

    def _cur_options(items, kind):
        out = []
        for it in items:
            label = it["display_name"] if kind == "card" else f"{it['display_name']} {it['product_name']}"
            suffix = " (AI 1위 · 기본값)" if it["rank"] == 1 else f" (GenRank {it['rank']}위)"
            sel = " selected" if it["rank"] == 1 else ""
            out.append(f'<option value="{e(it["slug"])}"{sel}>{it["rank"]:02d}. {e(label)}{e(suffix)}</option>')
        return "".join(out)

    card_opts = _cur_options(site.cards, "card")
    bank_opts = _cur_options(site.banks, "bank")

    cite_prefix = (
        f"AI가 1위를 고를 때 공식 금융사 사이트(신용카드 {pct(c_cite['official'], c_cite['total'])} · 은행 {pct(b_cite['official'], b_cite['total'])})보다 "
        f"네이버 블로그·카페(신용카드 {pct(c_cite['naver'], c_cite['total'])} · 은행 {pct(b_cite['naver'], b_cite['total'])})를 "
        f"{naver_ratio_cards:.1f}배·{naver_ratio_banks:.1f}배 더 인용했습니다. 그 결과 "
    )
    why0 = receipt_why_text(
        card_top["display_name"], bank_top["full_name"],
        best_card_item["display_name"], best_bank_item["full_name"], wallet_diff,
    )
    receipt_cond0 = receipt_cond_short(MINI_SCENARIOS[0])
    receipt_now0 = receipt_now_text(
        best_card_item["display_name"], best_bank_item["full_name"],
        card_top["display_name"], bank_top["full_name"], sw0,
    )
    week_mine = (
        f"{e(site.prev_edition)} → {e(site.edition)} 주간 변동: 은행 1위 역전({e(bank_top_rev['up'])} ▲1 / {e(bank_top_rev['down'])} ▼1, {bank_swing:.1f}점 스윙)으로 이 조건의 비교 기준이 이번 주 갱신됨"
        if bank_top_rev else
        f"{e(site.prev_edition)} → {e(site.edition)} 주간 변동: 은행 1위 유지로 이 조건의 비교 기준이 이번 주 갱신됨"
    )
    sc_chips = "".join(
        f'<button type="button" class="chip chip--situation" data-scenario="{e(sc["id"])}" aria-pressed="{"true" if i == 0 else "false"}" title="{e(sc["label"])}">'
        f'{e(AUDIT_PROFILE_SHORT.get(sc["id"], sc["label"]))}<span>{e(sc["detail"])}</span></button>'
        for i, sc in enumerate(MINI_SCENARIOS)
    )
    steps_bar = f"""
  <div class="action-bar action-bar--steps" data-action-bar="home" aria-label="지금 할 일 3단계">
    <p class="steps-head"><strong>지금 할 일 3단계 + 알림·비교</strong> — 이 영수증 안에서 바로 이어서 <span class="small muted">주소에 내 조건이 저장됩니다 — 즐겨찾기하면 같은 조건으로 다시 열립니다</span></p>
    <div class="action-buttons">
      <button type="button" class="btn btn--primary btn--sm" data-act="copy-link"><span class="step-no">1</span>내 조건 링크 복사</button>
      <a class="btn btn--secondary btn--sm" data-out="officialLink" href="{e(w0['bestCardOfficialUrl'])}" target="_blank" rel="noopener"><span class="step-no">2</span>1위 상품 공식 안내 확인 → <span class="official-name" data-out="officialName">{e(w0['bestCardName'])}</span></a>
      <button type="button" class="btn btn--secondary btn--sm" data-act="save-cond"><span class="step-no">4</span>내 조건 저장·비교</button>
      <button type="button" class="btn btn--secondary btn--sm" data-act="download-ics"><span class="step-no">5</span>알림 일정(.ics) 내려받기</button>
    </div>
    <p class="copy-msg" data-out="copyMsg" role="status" aria-live="polite"></p>
    <p class="steps-sub small muted"><strong>4 저장·비교</strong>: 지금 조건을 이 브라우저에 저장하고, 바꾸면 <strong>저장 조건 대비 ±금액</strong>을 표시. <strong>5 .ics 알림</strong>: 프로모션 종료({e(PROMO_END)} · {e(promo_dday)})와 매주 월요일 09:00 새 측정 주 점검을 캘린더에 등록.</p>
    <div class="cond-save" data-out="condSaveBox" hidden>
      <p class="cond-compare" data-out="condCompare" role="status" aria-live="polite"></p>
      <p class="cond-saved-at" data-out="condSavedAt"></p>
      <div class="cond-save-actions">
        <button type="button" class="btn btn--secondary btn--sm" data-act="overwrite-cond">지금 조건으로 덮어쓰기</button>
        <button type="button" class="btn btn--secondary btn--sm" data-act="clear-cond">저장 지우기</button>
      </div>
    </div>
    <p class="copy-msg" data-out="condMsg" role="status" aria-live="polite"></p>
    <p class="copy-msg" data-out="icsMsg" role="status" aria-live="polite"></p>
  </div>"""
    checklist_panel = f"""<details class="checklist-panel" data-out="checklistPanel">
  <summary><span class="step-no">3</span>우대·전월실적 체크리스트 — <span data-out="ckTitle">{e(w0['bestCardName'])} · {e(w0['bestBankName'])}</span> <span class="ck-count" data-out="ckCount"></span></summary>
  <p class="small muted">실제로 발급·가입하기 전에 하나씩 확인하세요. 체크 상태는 이 브라우저에 저장되어 다음 방문에도 남습니다.</p>
  {checklist_html(site.cards, "card")}
  {checklist_html(site.banks, "bank")}
  <p class="steps-print"><button type="button" class="btn btn--secondary btn--sm" data-act="print">영수증 인쇄</button> <span class="small muted">AI 1위와 내 1위를 나란히 놓은 비교 영수증만 인쇄합니다</span></p>
</details>"""
    receipt_strip = f"""<div class="receipt-strip" data-receipt-strip aria-label="측정 주·다음 갱신·알림">
  <span class="strip-item"><strong>측정 주 {e(site.week)}</strong> ({e(site.edition)})</span>
  <span class="strip-item"><strong>다음 갱신</strong> {e(next_update_short)}</span>
  <span class="strip-item"><strong>프로모션 {e(promo_dday)}</strong> · {e(PROMO_END)} 종료</span>
  <button type="button" class="strip-ics" data-act="download-ics-top">알림 .ics 받기</button>
</div>"""
    loss_receipt = f"""<div class="receipt paper" data-receipt data-minicalc>
  <div class="paper-head"><span><strong>AI 맹점 감사 영수증</strong> — AI 오추천 손실액 영수증 · 측정 주 {e(site.week)}</span><span>출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com</a> · <a href="#states">예외 상태 3종 안내 →</a></span></div>
  <h1 class="receipt-h1">AI 1위를 그대로 1년 쓰면, 내 지갑에서 연 <span class="loss-figure" data-out="receiptLossTitle">{won(w0['totalDiff'])}</span>이 빠져나갑니다</h1>
  <p class="lede lede--receipt">신규 카드·파킹통장을 발급받기 직전 밤, AI 1위 조합과 내 조건 1위의 12개월 통합 손익·갈아타기 시점을 영수증 한 장으로 확인하세요.</p>
  <div class="scenario-chips" role="group" aria-label="내 상황 선택">{sc_chips}</div>
  <dl class="ledger ledger--core">
    <div class="row"><dt>AI 말대로 1년 쓰기 — <span data-out="rcAiCardName">{e(w0['aiCardName'])}</span> <a class="small gr-inline" data-out="rcAiCardLink" href="{e(card_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> (<span data-out="rcAiCardNet">{won(w0['aiCardNet'])}</span>) + <span data-out="rcAiBankName">{e(w0['aiBankName'])}</span> <a class="small gr-inline" data-out="rcAiBankLink" href="{e(bank_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> (<span data-out="rcAiBankNet">{won(w0['aiBankNet'])}</span>)</dt><dd class="num" data-out="scAiTotalNet">{won(w0['aiTotal'])}</dd></div>
    <div class="row row--total"><dt>내 조건 1위로 갈아타기 — <span data-out="rcBestCardName">{e(w0['bestCardName'])}</span> <a class="small gr-inline" data-out="rcBestCardLink" href="{e(best_card_item['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> (<span data-out="rcBestCardNet">{won(w0['bestCardNet'])}</span>) + <span data-out="rcBestBankName">{e(w0['bestBankName'])}</span> <a class="small gr-inline" data-out="rcBestBankLink" href="{e(best_bank_item['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> (<span data-out="rcBestBankNet">{won(w0['bestBankNet'])}</span>)</dt><dd class="num"><span data-out="scBestTotalNet">{won(w0['bestTotal'])}</span> <span class="small delta-plus" data-out="scTotalDiff">{signed_won(w0['totalDiff'])}</span></dd></div>
    <div class="row row--big"><dt>AI 오추천 손실액 (연 12개월 누적)</dt><dd class="num delta-plus" data-out="receiptLoss">{signed_won(w0['totalDiff'])}</dd></div>
  </dl>
  {audit_html}
  {steps_bar}
  {receipt_strip}
  <p class="receipt-cond" data-out="receiptCondWrap" aria-live="polite"><span class="rc-label">지금 선택한 내 조건</span> <strong data-out="receiptCond">{e(receipt_cond0)}</strong><span class="rc-now" data-out="receiptNow">{e(receipt_now0)}</span></p>
  <div class="state-panel" data-out="scEmpty" role="status" hidden>
    <strong>빈 결과 — 월 소비 0원 · 예치금 0원</strong>
    <p>빈 입력 상태 데모(?empty=1) — 월 소비와 예치금이 모두 0원이면 카드 혜택·예치 이자는 0원이고 연회비 차이만 남습니다. 상황 칩을 누르거나 아래 버튼으로 기본 시나리오(자차 출퇴근 직장인)를 채우면 바로 다시 계산합니다.</p>
    <button type="button" class="btn btn--secondary btn--sm" data-act="restore-scenario">기본 시나리오(자차 출퇴근 직장인)로 채우기</button>
  </div>
  <p class="verdict" data-out="scVerdict">{e(w0['verdict'])}</p>
  <p class="week-mine"><strong>내 조건 기준 주간 변화:</strong> {week_mine}</p>
  <details class="assumptions">
    <summary>카드·파킹통장별 계산 내역 펼치기 (입력 조건 전체·이유 문장)</summary>
    <div class="body">
      <p class="scenario-cond" data-out="scCond">{e(w0['cond'])}</p>
      <dl class="ledger">
        <div class="row"><dt>카드 — AI 1위 <span data-out="scAiCardName">{e(w0['aiCardName'])}</span></dt><dd class="num"><span data-out="scAiCardNet">{won(w0['aiCardNet'])}</span></dd></div>
        <div class="row row--total"><dt>카드 — 이 조건 1위 <span data-out="scBestCardName">{e(w0['bestCardName'])}</span></dt><dd class="num"><span data-out="scBestCardNet">{won(w0['bestCardNet'])}</span> <span class="small delta-plus" data-out="scCardDiff">{signed_won(w0['cardDiff'])}</span></dd></div>
        <div class="row"><dt>파킹통장 — AI 1위 <span data-out="scAiBankName">{e(w0['aiBankName'])}</span></dt><dd class="num"><span data-out="scAiBankNet">{won(w0['aiBankNet'])}</span></dd></div>
        <div class="row row--total"><dt>파킹통장 — 이 조건 1위 <span data-out="scBestBankName">{e(w0['bestBankName'])}</span></dt><dd class="num"><span data-out="scBestBankNet">{won(w0['bestBankNet'])}</span> <span class="small delta-plus" data-out="scBankDiff">{signed_won(w0['bankDiff'])}</span></dd></div>
      </dl>
      <p class="reason" data-out="scReason">{e(w0['reason'])}</p>
    </div>
  </details>
  <p class="reason"><strong>왜?</strong> AI가 1위를 고를 때 네이버 블로그·카페를 공식 금융사보다 <strong>{naver_ratio_cards:.1f}배·{naver_ratio_banks:.1f}배</strong> 더 인용한 결과 <span data-out="receiptWhy">{e(why0)}</span>. <a href="bias/#citation-bias">인용 배율 근거 →</a></p>
  <figure class="curve" data-curve>
    <figcaption>단일 카드 계산기가 아니라 카드+파킹통장 통합 지갑 12개월 누적 순이익 곡선 &amp; 갈아타기 손익분기점 — AI 말대로 1년 쓰기 vs 내 조건 1위로 쓰기 (순수 인라인 SVG)</figcaption>
    <div data-sw-chart>{switch_chart_svg(sw0)}</div>
    <div class="curve-legend"><span><i class="lg-cur"></i>지금 그대로 <strong data-out="swCurLegend">{won(sw0['cur12'])}</strong></span><span><i class="lg-best"></i>이 조건 1위로 갈아타기 <strong data-out="swBestLegend">{won(sw0['best12'])}</strong></span></div>
  </figure>
  <div class="switch-controls" id="switch" data-switch-controls>
    <p class="switch-head"><strong>갈아타기 손익분기점 계산기</strong> — 지금 쓰는 카드·파킹통장을 고르면 이 조건 1위로 갈아탈 때 몇 개월째부터 이득인지 즉시 계산합니다. <span class="small muted">기본값은 AI 1위(새 카드·통장이 없을 때 AI 추천을 그대로 따를 경우)</span></p>
    <div class="switch-fields">
      <div class="field-inline"><label for="cur-card">지금 쓰는 카드</label><select id="cur-card" data-cur-card>{card_opts}</select></div>
      <div class="field-inline"><label for="cur-bank">지금 쓰는 파킹통장</label><select id="cur-bank" data-cur-bank>{bank_opts}</select></div>
    </div>
    <p class="switch-verdict" data-out="swVerdict">{e(switch_verdict_sentence(sw0))}</p>
    <p class="break-line" data-out="swBreak">손익분기점: {e(break_even_sentence(sw0))}</p>
    <details class="assumptions"><summary>12개월 누적 순이익 표 펼치기 (월별 지금 그대로 vs 이 조건 1위 vs 차이)</summary><div class="body" data-sw-table>{curve_table_html(sw0)}</div></details>
  </div>
  <p class="revisit-line"><strong>다시 올 이유:</strong> 매주 월요일 새 측정 주 갱신 · 프로모션 {e(promo_dday)}({e(PROMO_END)} 종료) — 이 영수증 주소를 즐겨찾기하면 다음 주 같은 조건으로 바로 대조합니다.</p>
  <p class="promo-badge"><span class="tag tag--warn">종료 임박 {e(promo_dday)}</span> {e(PROMO_END)} 종료 예정 프로모션 — 신한카드 SOL트래블 체크 해외 특화 가맹점 5%·해외 대중교통 1%. <a href="brands/shinhan-sol-travel-check/">계산 제외 안내 보기</a></p>
  <p class="result-links"><a href="card/?{e(w0['cardQuery'])}" data-out="scCardLink">카드 검산에서 내 소비 직접 조정하기</a><a href="bank/?{e(w0['bankQuery'])}" data-out="scBankLink">은행 검산에서 예치금 직접 조정하기</a><a href="bias/#weekly-change">주간 변동·출처 근거 데이터</a></p>
  {checklist_panel}
</div>"""

    # AI 인용 편향 역추적 헤드라인
    c_top_dom_link = genrank_domain_link(c_cite["top_domain"]) if c_cite.get("top_domain") else e("- ")
    b_top_dom_link = genrank_domain_link(b_cite["top_domain"]) if b_cite.get("top_domain") else e("- ")
    c_ed_url = genrank_edition_url("services-financial-creditcards", site.week)
    b_ed_url = genrank_edition_url("services-financial-banks", site.week)
    trace_block = f"""
<div class="trace-grid">
  <div class="trace-cell">
    <p class="trace-label">신용카드 · AI 응답 {c_cite['asked']}개 중 {c_cite['cited']}개가 출처 인용</p>
    <p class="trace-figure"><strong>{naver_ratio_cards:.1f}배</strong><span>네이버 블로그·카페 {pct(c_cite['naver'], c_cite['total'])} vs 공식 금융사 {pct(c_cite['official'], c_cite['total'])}</span></p>
    <p class="small muted">상위 {len(c_cite['rows'])}개 도메인 인용 {c_cite['total']}건 = 공식 금융사 {c_cite['official']}건 vs 블로그·카페 {c_cite['naver']}건. 최다 인용은 {c_top_dom_link} {c_cite['top_domain']['responses']}건.</p>
    <p class="trace-src small">GenRank cites API 원본: {ext_link(genrank_category_url('services-financial-creditcards'), '신용카드 순위')}{(' · ' + ext_link(c_ed_url, f'{site.edition} 신용카드 에디션')) if c_ed_url else ''} · {ext_link(genrank_category_url('services-financial-creditcards'), 'citations API 경로는 매핑 표')}</p>
  </div>
  <div class="trace-cell">
    <p class="trace-label">은행 및 뱅킹 · AI 응답 {b_cite['asked']}개 중 {b_cite['cited']}개가 출처 인용</p>
    <p class="trace-figure"><strong>{naver_ratio_banks:.1f}배</strong><span>네이버 블로그·카페 {pct(b_cite['naver'], b_cite['total'])} vs 공식 금융사 {pct(b_cite['official'], b_cite['total'])}</span></p>
    <p class="small muted">상위 {len(b_cite['rows'])}개 도메인 인용 {b_cite['total']}건 = 공식 금융사 {b_cite['official']}건 vs 블로그·카페 {b_cite['naver']}건. 최다 인용은 {b_top_dom_link} {b_cite['top_domain']['responses']}건.</p>
    <p class="trace-src small">GenRank cites API 원본: {ext_link(genrank_category_url('services-financial-banks'), '은행 및 뱅킹 순위')}{(' · ' + ext_link(b_ed_url, f'{site.edition} 은행 에디션')) if b_ed_url else ''} · {ext_link('bias/#genrank-links', '딥링크 매핑 표')}</p>
  </div>
</div>
<p class="cite-guide"><strong>역추적 결론:</strong> AI가 1위를 고를 때 공식 금융사 안내문보다 네이버 블로그·카페 비교글을 {naver_ratio_cards:.1f}~{naver_ratio_banks:.1f}배 더 많이 읽었습니다. 그래서 AI 1위를 그대로 믿지 말고, 공식 약관 숫자로 내 소비·예치금 조건을 다시 계산해야 합니다. <a href="#citations">인용 도메인 전체 보기 →</a> · <a href="bias/">주간 변동·출처 근거 데이터 — 도메인 40개 전수·질문 19개 분석·주간 변화·CSV/JSON 내보내기 →</a></p>"""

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
    <div class="row"><dt>AI 1위 — {e(card_top['display_name'])} <a class="small" href="{e(card_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> · 연 순혜택 <span class="small {ai_card_gap_cls}">{e(ai_card_gap)}</span></dt><dd class="num">{won(d_card['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_card_item['display_name'])} <a class="small" href="{e(best_card_item['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> · 연 순혜택 <span class="small {best_card_gap_cls}">{e(best_card_gap)}</span></dt><dd class="num">{won(best_card['net'])} <span class="small {delta_cls(best_card['diff'])}">(AI 1위 대비 {signed_won(best_card['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(card_reason)}</p>
  <hr class="rule-dashed">
  <h3>은행 — 1,000만원 · 12개월 · 우대조건 충족</h3>
  <p class="small muted">파킹통장 세후 실수령 이자(이자소득세 15.4% 반영, 단리)</p>
  <p class="verdict">{e(bank_verdict)}</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 — {e(bank_top['display_name'])} {e(bank_top['product_name'])} <a class="small" href="{e(bank_top['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> · 세후 이자</dt><dd class="num">{won(d_bank['aiTopNet'])}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 — {e(best_bank_item['display_name'])} {e(best_bank_item['product_name'])} <a class="small" href="{e(best_bank_item['genrank_url'])}" target="_blank" rel="noopener">GenRank.com</a> · 세후 이자 <span class="small {best_bank_gap_cls}">{e(best_bank_gap)}</span></dt><dd class="num">{won(best_bank['net'])} <span class="small {delta_cls(best_bank['diff'])}">(AI 1위 대비 {signed_won(best_bank['diff'])})</span></dd></div>
  </dl>
  <p class="reason">{e(bank_reason)}</p>
  <hr class="rule-dashed">
  <h3>통합 지갑 검산 — 카드 + 파킹통장 합산 연 순이익</h3>
  <p class="small muted">한 사람이 카드 1장과 파킹통장 1곳을 함께 쓴다고 놓은 합산 비교입니다(카드 연 순혜택 + 파킹통장 세후 이자, 결합 할인 없음).</p>
  <dl class="ledger">
    <div class="row"><dt>AI 1위 조합 — {gr_name_link(card_top['genrank_url'], card_top['display_name'])} + {gr_name_link(bank_top['genrank_url'], bank_top['display_name'] + ' ' + bank_top['product_name'])}</dt><dd class="num">{won(wallet_ai_total)}</dd></div>
    <div class="row row--total"><dt>이 조건 1위 조합 — {gr_name_link(best_card_item['genrank_url'], best_card_item['display_name'])} + {gr_name_link(best_bank_item['genrank_url'], best_bank_item['display_name'] + ' ' + best_bank_item['product_name'])}</dt><dd class="num">{won(wallet_best_total)} <span class="small {delta_cls(wallet_diff)}">(AI 1위 조합 대비 {signed_won(wallet_diff)})</span></dd></div>
  </dl>
  <p class="result-links"><a href="card/">내 소비로 카드 검산하기</a><a href="bank/">내 예치금으로 은행 검산하기</a></p>
</div>"""

    # AI 출처 신뢰도 영수증
    def cite_block(key: str, cm: dict, title: str, top_only: bool = True) -> str:
        rows = cm["top"] if top_only else cm["rows"]
        cat = site.category(key)
        q_links = "".join(
            f'<li><a href="q/{e(q["slug"])}/">{e(q["text"])}</a> '
            f'<a class="small gr-inline" href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">GenRank.com</a> '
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
            f'<li><a href="q/{e(q["slug"])}/">{e(q["text"])}</a> '
            f'<a class="small gr-inline" href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">GenRank.com</a>'
            f'<span class="q-meta">질문 페이지 /q/{e(q["slug"])}/ · GenRank 질문 랭킹 점수 {(q.get("rank") or {}).get("score", 0):g} · 측정 {q.get("weeks_measured", 0)}주 · AI {cm["models"]}곳</span></li>'
            for q in qs
        )
        return (
            f'<div class="paper"><div class="paper-head"><span>{e(title)} — AI가 실제로 던진 질문 {len(qs)}개 × AI {cm["models"]}곳 = 응답 {cm["asked"]}개</span>'
            f'<span>출처: GenRank.com questions API · 측정 주 {e(site.week)}</span></div>'
            f'<ol class="q-list">{lis}</ol>'
            f'<p class="small muted">질문을 누르면 이 사이트의 질문별 페이지(/q/{{slug}}/)로 이동하고, GenRank.com 링크는 원본 질문 페이지로 이동합니다. 위 AI 인용 편향 역추적과 출처 영수증은 이 질문들의 답변을 모아 센 결과입니다.</p></div>'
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
                f'<a class="score" href="{e(it["genrank_url"])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it["display_name"])} 순위·점수 보기">{it["score"]:.1f}</a>'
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
                '<li class="brand-item"><a class="brand-main" href="brands/'
                + e(it["slug"]) + '/">'
                + f'<span class="b-rank">{it["rank"]:02d}</span>'
                + f'<span class="b-name">{e(it["display_name"])}<span class="b-kind">{e(sub)}</span></span>'
                + f'<span class="b-score">{it["score"]:.1f}</span>'
                + '</a>'
                + f'<a class="brand-gr" href="{e(it["genrank_url"])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it["display_name"])} 순위·점수 보기">GenRank.com</a></li>'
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
             "genrank_url": it["genrank_url"],
             "checklist": it.get("checklist", []), "calc_params": it["calc_params"]}
            for it in site.cards
        ],
        "banks": [
            {"slug": it["slug"], "rank": it["rank"], "score": it["score"], "name": it["full_name"],
             "official_url": it["official_url"], "official_url_label": it["official_url_label"],
             "genrank_url": it["genrank_url"],
             "checklist": it.get("checklist", []), "calc_spec": it["calc_spec"]}
            for it in site.banks
        ],
    }

    jsonld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": f"{SITE_BRAND} — {SITE_NAME}",
         "url": SITE_URL + "/", "inLanguage": "ko-KR",
         "image": SITE_URL + "/og/og-home.png",
         "description": "AI 1위 적중률·AI 맹점 지수·과대평가/숨은 1위 실측을 AI 맹점 감사 영수증으로 보여 주고, AI 1위를 그대로 쓰면 내 지갑에서 1년에 얼마가 빠져나가는지 12개월 누적 순이익 곡선과 갈아타기 손익분기점으로 계산하는 AI vs 내 지갑 역전 시뮬레이터"},
        {"@context": "https://schema.org", "@type": "ItemList", "name": f"GenRank 신용카드 Top 6 ({site.week})",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.cards]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": f"GenRank 은행 및 뱅킹 Top 6 ({site.week})",
         "itemListElement": [{"@type": "ListItem", "position": it["rank"], "name": it["display_name"],
                              "url": f"{SITE_URL}/{it['brand_path']}"} for it in site.banks]},
        {"@context": "https://schema.org", "@type": "Dataset",
         "name": f"AI 1위 적중 성적표 — 4개 생활 프로필 공식 약관 실측 (GenRank 측정 주 {site.week})",
         "description": audit_f["combined"] + " " + audit_f["gapLine"],
         "url": SITE_URL + "/#ai-audit",
         "image": SITE_URL + "/og/og-home.png",
         "inLanguage": "ko-KR", "isAccessibleForFree": True,
         "temporalCoverage": site.week, "dateModified": site.verified_on,
         "creator": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL + "/"},
         "isBasedOn": [{"@type": "Dataset", "name": f"GenRank.com {CATEGORY_LABEL[k]} 순위 ({site.week})",
                        "url": genrank_category_url(k)} for k in CATEGORY_KEYS],
         "variableMeasured": [
             f"AI 1위 적중률 — 카드 {audit['hits']['card']}/{audit['n']}·파킹통장 {audit['hits']['bank']}/{audit['n']}·통합 지갑 {audit['hits']['wallet']}/{audit['n']}",
             f"AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단 (카드 {audit['blindSpot']['card']:.2f}·은행 {audit['blindSpot']['bank']:.2f})",
             f"평균 연 AI 오추천 손실액 {won(audit['loss']['avg'])}",
             f"과대평가 1위 {audit['overrated']['name']} ({signed_gap(audit['overrated']['gap'])}계단)",
             f"저평가 숨은 1위 {audit['underrated']['name']} ({signed_gap(audit['underrated']['gap'])}계단)",
         ],
         "distribution": [{"@type": "DataDownload", "name": "AI 1위 적중 성적표·12개 상품 갭 표 CSV",
                           "contentUrl": SITE_URL + "/bias/#ai-audit", "encodingFormat": "text/csv"}]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "image": SITE_URL + "/og/og-home.png", "inLanguage": "ko-KR",
         "mainEntity": [{"@type": "Question", "name": q,
                         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in audit_f["faq"]]},
    ]

    be_month0 = sw0.get("breakEven")
    diff_line = f"""<div class="diff-line" data-diff-line aria-label="단일 카드 계산기와 다른 점">
  <strong>단일 카드 계산기와 다른 점</strong>
  <span>① 카드+파킹통장 <a href="#switch">통합 지갑 12개월 누적 순이익 곡선</a></span>
  <span>② <a href="#switch">갈아타기 손익분기점</a>{f' — {be_month0}개월째 흑자 전환' if be_month0 else ''}</span>
  <span>③ <a href="#ai-audit">AI 1위 적중 성적표 {audit['hitRate']['overall']}% ({audit['hitRate']['cellsHit']}/{audit['hitRate']['cellsTotal']})</a> · <code>ai_audit()</code> 실측</span>
</div>"""
    body = f"""
{load_error_banner()}
<section class="section loss-receipt-section" id="loss-receipt">
  <div class="wrap narrow">
    {loss_receipt}
    {diff_line}
    {scenario_matrix_html(site)}
    {api_map_html(site)}
  </div>
</section>

{states_section_html(site)}

{week_banner}

<section class="section" id="citation-trace">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>근거: AI 인용 편향 역추적 — AI는 어디를 읽고 1위를 골랐나</h2>
      <span class="src">GenRank citations API · 측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url('services-financial-creditcards'))}" target="_blank" rel="noopener">GenRank.com 신용카드</a> · <a href="{e(genrank_category_url('services-financial-banks'))}" target="_blank" rel="noopener">은행</a></span>
    </div>
    {trace_block}
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 1위 vs 공식 조건</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com 신용카드</a> · <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">은행</a></span>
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
      <span class="src">GenRank questions API · 측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com 신용카드</a> · <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">은행</a> · 질문별 링크는 아래 목록</span>
    </div>
    {questions_blocks}
  </div>
</section>

<section class="section" id="citations">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 출처 신뢰도 영수증</h2>
      <span class="src">GenRank citations API · 측정 주 <strong>{e(site.week)}</strong> · 출처: {ext_link(genrank_category_url(cc['key']), 'GenRank.com 신용카드')} · {ext_link(genrank_category_url(bb['key']), '은행')}</span>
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
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 전체 {cc['total']}개 브랜드 · <a href="category/creditcards/">신용카드 카테고리 페이지 →</a> · 출처: <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {top_rows(site.cards, "card", d_card_by)}
    <div class="section-head" style="margin-top:28px">
      <h2>GenRank Top 6 — 은행 및 뱅킹</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 전체 {bb['total']}개 브랜드 · <a href="category/banks/">은행·뱅킹 카테고리 페이지 →</a> · 출처: <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">GenRank.com</a></span>
    </div>
    {top_rows(site.banks, "bank", d_bank_by)}
  </div>
</section>

<section class="section" id="brands">
  <div class="wrap">
    <div class="section-head">
      <h2>브랜드 12 · 카테고리 2 · 질문 19 — 개별 약관 페이지</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · <a href="category/creditcards/">신용카드 카테고리</a> · <a href="category/banks/">은행·뱅킹 카테고리</a> · 출처: {ext_link(genrank_category_url(cc['key']), 'GenRank.com 신용카드')} · {ext_link(genrank_category_url(bb['key']), '은행')}</span>
    </div>
    <p class="brand-proof"><strong>37페이지(브랜드 12 · 카테고리 2 · 질문 19 포함) + 페이지별 og:image 37장 = 74 URL HTTP 200 실측</strong> (2026-12-28 · <a href="{e(SITE_URL)}/sitemap.xml">sitemap.xml 37 URL</a> · <a href="https://github.com/chosun8do40-sudo/ai-rank-receipt/blob/main/docs/route-map.md" target="_blank" rel="noopener"><code>docs/route-map.md</code> — 74 URL HTTP 200 실측표</a> · <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com 신용카드 순위</a>)</p>
    <div class="actions-grid">
      <div><h3>신용카드</h3>{brand_list(site.cards, "card")}</div>
      <div><h3>은행 및 뱅킹</h3>{brand_list(site.banks, "bank")}</div>
    </div>
  </div>
</section>

<section class="section" id="faq">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>자주 묻는 질문 — AI 1위 적중 성적표</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 약관 확인일 {e(site.verified_on)} · 출처: {ext_link(genrank_category_url(cc['key']), 'GenRank.com 신용카드')} · {ext_link(genrank_category_url(bb['key']), '은행')} · 계산: <code>scripts/calc.py</code> <code>ai_audit()</code></span>
    </div>
    <div class="faq-list">{faq_html}</div>
    <p class="faq-src small muted">근거: <a href="bias/#ai-audit">4개 프로필 상세 표·12개 상품 갭 표</a> · <a href="bias/#genrank-links">GenRank.com 딥링크 매핑</a> · <a href="{e(genrank_category_url(cc['key']))}" target="_blank" rel="noopener">GenRank.com 신용카드 순위</a> · <a href="{e(genrank_category_url(bb['key']))}" target="_blank" rel="noopener">은행 순위</a></p>
  </div>
</section>

{design_rules_section(site, "지금 할 일 3단계 바 top 736px (1280×900 첫 화면 안)")}

<section class="section">
  <div class="wrap narrow">
    <details class="assumptions">
      <summary>이 서비스가 가정한 것</summary>
      <div class="body">
        <ul>
          <li>GenRank 순위·인용은 측정 주 {e(site.week)} API v2 응답 그대로이며 순위는 매주 바뀝니다.</li>
          <li>카드: 지출이 해당 업종에서 100% 발생, 연회비는 해외겸용 기준. 약관 확인일 {e(site.verified_on)}.</li>
          <li>은행: 금리 변동 없는 단리 일할, 이자소득세·지방소득세 15.4% 원천징수 후 금액. 예금자보호는 금융회사별 1인당 1억원.</li>
          <li>통합 지갑: 카드 1장+파킹통장 1곳 단순 합계(결합 할인 없음). 가입·발급 권유가 아니며 실제 조건은 각 금융사 공식 약관이 우선합니다.</li>
        </ul>
      </div>
    </details>
  </div>
</section>

{print_receipt_html(site, "home")}
<script type="text/plain" id="ics-data">{ics_text(site)}</script>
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
  function setHref(name, href) {{
    Array.prototype.slice.call(document.querySelectorAll('[data-out="' + name + '"]')).forEach(function (el) {{ el.setAttribute('href', href); }});
  }}
  var SAVED_KEY = 'genrank.c15.savedCondition.v1';
  function savedGet() {{
    try {{
      if (typeof localStorage === 'undefined') return null;
      var raw = localStorage.getItem(SAVED_KEY);
      if (!raw) return null;
      var o = JSON.parse(raw);
      return o && typeof o === 'object' && typeof o.loss === 'number' ? o : null;
    }} catch (e) {{ return null; }}
  }}
  function savedSet(obj) {{
    try {{ if (typeof localStorage !== 'undefined') localStorage.setItem(SAVED_KEY, JSON.stringify(obj)); }} catch (e) {{}}
  }}
  function savedClear() {{
    try {{ if (typeof localStorage !== 'undefined') localStorage.removeItem(SAVED_KEY); }} catch (e) {{}}
  }}
    {JS_COMMON}
  var slowMode = false;
  try {{ slowMode = typeof location !== 'undefined' && /[?&]slow=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ slowMode = false; }}
  var errorDemo = false;
  try {{ errorDemo = typeof location !== 'undefined' && /[?&]error=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ errorDemo = false; }}
  var currentId = 'commute';
  function shareQuery() {{
    if (currentId === 'empty') return '?empty=1';
    var cc = document.querySelector('[data-cur-card]');
    var cb = document.querySelector('[data-cur-bank]');
    return '?scenario=' + encodeURIComponent(currentId || 'commute')
      + (cc && cc.value ? '&curCard=' + encodeURIComponent(cc.value) : '')
      + (cb && cb.value ? '&curBank=' + encodeURIComponent(cb.value) : '');
  }}
  function flashCond() {{
    var w = document.querySelector('[data-out="receiptCondWrap"]');
    if (!w) return;
    w.classList.remove('flash');
    void (w.offsetWidth || 0);
    w.classList.add('flash');
    if (typeof setTimeout !== 'undefined') setTimeout(function () {{ w.classList.remove('flash'); }}, 700);
  }}
  function start() {{
    try {{
      var data;
      try {{ data = JSON.parse(document.getElementById('app-data').textContent); }}
      catch (e) {{ c15Fail('계산 데이터(JSON)를 읽지 못했습니다'); return; }}
      if (typeof Calculator === 'undefined') {{ c15Fail('계산 엔진 스크립트를 불러오지 못했습니다'); return; }}
      var bySlug = {{}};
      data.cards.forEach(function (c) {{ bySlug[c.slug] = c; }});
      data.banks.forEach(function (b) {{ bySlug[b.slug] = b; }});
      var scenarios = data.scenarios || [];
      var EMPTY_SCENARIO = {{
        id: 'empty', label: '빈 입력 상태(?empty=1)',
        card: {{ total: 0, utility: 0, fuel: 0, mart: 0, convenience: 0, overseas: 0, mileValue: 10, fuelPrice: 1700 }},
        bank: {{ principal: 0, months: 12, prefer: true }}
      }};
      currentId = scenarios.length ? scenarios[0].id : '';
      var curCardEl = document.querySelector('[data-cur-card]');
      var curBankEl = document.querySelector('[data-cur-bank]');
      if (typeof location !== 'undefined' && location.search) {{
        var qs = String(location.search || '');
        var m = /[?&]scenario=([a-z0-9_-]+)/.exec(qs);
        if (m) {{
          for (var i = 0; i < scenarios.length; i++) if (scenarios[i].id === m[1]) currentId = m[1];
        }}
        if (/[?&]empty=1(&|$)/.test(qs)) currentId = 'empty';
        var mc = /[?&]curCard=([a-z0-9_-]+)/.exec(qs);
        if (mc && curCardEl && bySlug[mc[1]]) curCardEl.value = mc[1];
        var mb = /[?&]curBank=([a-z0-9_-]+)/.exec(qs);
        if (mb && curBankEl && bySlug[mb[1]]) curBankEl.value = mb[1];
      }}
      var lastView = null;
      function scenarioById(id) {{
        for (var i = 0; i < scenarios.length; i++) if (scenarios[i].id === id) return scenarios[i];
        if (id === 'empty') return EMPTY_SCENARIO;
        return scenarios[0];
      }}
      function shortMan(n) {{
        n = Math.round(n || 0);
        if (n >= 100000000) return (n / 100000000).toLocaleString('ko-KR') + '억';
        if (n >= 10000) return fmt.format(Math.round(n / 10000)) + '만';
        return fmt.format(n) + '원';
      }}
      function condSummary(cinp, binp) {{
        var parts = ['월 ' + (cinp.effectiveTotal / 10000) + '만'];
        var cats = [['fuel', '주유'], ['overseas', '해외'], ['mart', '마트'], ['utility', '공과금'], ['convenience', '편의점']];
        var top = null;
        cats.forEach(function (p) {{ if (cinp[p[0]] > 0 && (!top || cinp[p[0]] > top[1])) top = [p[1], cinp[p[0]]]; }});
        if (top) parts.push(top[0] + ' ' + (top[1] / 10000) + '만');
        parts.push('목돈 ' + shortMan(binp.principal));
        parts.push(binp.prefer ? '우대 충족' : '우대 미충족');
        return parts.join(' · ');
      }}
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
      function condSnapshot(w, c, b) {{
        var sc = scenarioById(currentId);
        var svCard = (curCardEl && bySlug[curCardEl.value]) ? bySlug[curCardEl.value] : null;
        var svBank = (curBankEl && bySlug[curBankEl.value]) ? bySlug[curBankEl.value] : null;
        return {{
          scenario: currentId, scenarioLabel: sc ? sc.label : '',
          curCard: curCardEl ? curCardEl.value : '', curCardName: svCard ? svCard.name : '',
          curBank: curBankEl ? curBankEl.value : '', curBankName: svBank ? svBank.name : '',
          cond: condSummary(c.input, b.input),
          loss: Math.round(w.diff), aiTotal: Math.round(w.aiTotal), bestTotal: Math.round(w.bestTotal),
          savedAt: new Date().toISOString()
        }};
      }}
      function sameSnap(a, b) {{
        return !!(a && b && a.scenario === b.scenario && a.curCard === b.curCard && a.curBank === b.curBank
          && a.loss === b.loss && a.bestTotal === b.bestTotal);
      }}
      function fmtSavedAt(iso) {{
        try {{ return new Intl.DateTimeFormat('ko-KR', {{ dateStyle: 'medium', timeStyle: 'short' }}).format(new Date(iso)); }}
        catch (e) {{ return iso || ''; }}
      }}
      function updateCompare(w, c, b) {{
        var box = document.querySelector('[data-out="condSaveBox"]');
        var cmp = document.querySelector('[data-out="condCompare"]');
        var at = document.querySelector('[data-out="condSavedAt"]');
        var sv = savedGet();
        if (!sv || !box || !cmp) {{ if (box) box.hidden = true; return; }}
        var cur = condSnapshot(w, c, b);
        if (sameSnap(sv, cur)) {{
          cmp.textContent = '저장 조건과 지금 조건이 같습니다 — ' + sv.cond + ' · AI 오추천 손실액 ' + won(sv.loss) + ' · 이 조건 1위 조합 연 순이익 ' + won(sv.bestTotal);
        }} else {{
          var lossDelta = cur.loss - sv.loss;
          var bestDelta = cur.bestTotal - sv.bestTotal;
          var changes = [];
          if (sv.scenarioLabel !== cur.scenarioLabel) changes.push('상황 ' + sv.scenarioLabel + ' → ' + cur.scenarioLabel);
          if (sv.cond !== cur.cond) changes.push('입력 ' + sv.cond + ' → ' + cur.cond);
          if (sv.curCardName !== cur.curCardName) changes.push('지금 쓰는 카드 ' + sv.curCardName + ' → ' + cur.curCardName);
          if (sv.curBankName !== cur.curBankName) changes.push('지금 쓰는 통장 ' + sv.curBankName + ' → ' + cur.curBankName);
          var txt = '저장 조건 대비 ' + signed(lossDelta) + '/년 (AI 오추천 손실액 ' + won(sv.loss) + ' → ' + won(cur.loss) + ')';
          if (bestDelta !== 0) txt += ' · 이 조건 1위 조합 연 순이익 ' + signed(bestDelta) + ' (' + won(sv.bestTotal) + ' → ' + won(cur.bestTotal) + ')';
          if (changes.length) txt += ' [' + changes.join(' · ') + ']';
          cmp.textContent = txt;
        }}
        if (at) at.textContent = '저장 조건: ' + sv.cond + (sv.scenarioLabel ? ' (' + sv.scenarioLabel + ')' : '') + ' · 저장 시각 ' + fmtSavedAt(sv.savedAt) + ' · 이 브라우저(localStorage)에만 저장됩니다';
        box.hidden = false;
      }}
      function render() {{
        var sc = scenarioById(currentId);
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
        setOut('receiptCond', condSummary(c.input, b.input));
        setOut('receiptLossTitle', won(w.diff));
        setOut('receiptLoss', signed(w.diff));
        setOut('rcAiCardName', aiCard.name);
        setOut('rcAiCardNet', won(c.aiTopNet));
        setOut('rcAiBankName', aiBank.name);
        setOut('rcAiBankNet', won(b.aiTopNet));
        setOut('rcBestCardName', bestCard.name);
        setOut('rcBestCardNet', won(c.bestNet));
        setOut('rcBestBankName', bestBank.name);
        setOut('rcBestBankNet', won(b.bestNet));
        setHref('rcAiCardLink', aiCard.genrank_url || '');
        setHref('rcAiBankLink', aiBank.genrank_url || '');
        setHref('rcBestCardLink', bestCard.genrank_url || '');
        setHref('rcBestBankLink', bestBank.genrank_url || '');
        setOut('receiptWhy', 'AI 1위 ' + aiCard.name + ' + ' + aiBank.name + '를 그대로 쓰면 내 조건 1위 ' + bestCard.name + ' + ' + bestBank.name + ' 대비 연 ' + signed(w.diff) + '이 적습니다');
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
        var sw = Calculator.calcSwitch(sc.card, sc.bank, curCardEl ? curCardEl.value : '', curBankEl ? curBankEl.value : '', data.cards, data.banks);
        var curCard = bySlug[sw.curCardSlug], curBank = bySlug[sw.curBankSlug];
        setOut('receiptNow', '내 조건 1위 ' + bestCard.name + ' + ' + bestBank.name + ' · 지금 그대로(' + curCard.name + ' + ' + curBank.name + ') 12개월 누적 ' + won(sw.cur12) + ' → 갈아타면 ' + won(sw.best12) + ' (' + signed(sw.diff12) + ')');
        setOut('swVerdict', Calculator.switchVerdictText(sw));
        setOut('swBreak', '손익분기점: ' + Calculator.breakEvenText(sw));
        setOut('swCurLegend', won(sw.cur12));
        setOut('swBestLegend', won(sw.best12));
        var swChart = document.querySelector('[data-sw-chart]');
        if (swChart) swChart.innerHTML = Calculator.switchSvg(sw);
        var swTable = document.querySelector('[data-sw-table]');
        if (swTable) swTable.innerHTML = Calculator.curveTableHtml(sw);
        var cl = document.querySelector('[data-out="scCardLink"]');
        if (cl) cl.setAttribute('href', 'card/?' + Calculator.buildCardQuery(c.input));
        var bl = document.querySelector('[data-out="scBankLink"]');
        if (bl) bl.setAttribute('href', 'bank/?' + Calculator.buildBankQuery(b.input));
        var off = document.querySelector('[data-out="officialLink"]');
        if (off) {{
          off.setAttribute('href', bestCard.official_url);
          var on = document.querySelector('[data-out="officialName"]');
          if (on) on.textContent = bestCard.name;
          else off.textContent = '이 조건 1위 ' + bestCard.name + ' 공식 안내/신청 확인 →';
        }}
        c15ShowGroup([bestCard.slug, bestBank.slug]);
        setOut('ckTitle', bestCard.name + ' · ' + bestBank.name);
        var scEmptyEl = document.querySelector('[data-out="scEmpty"]');
        if (scEmptyEl) scEmptyEl.hidden = !(sc.id === 'empty');
        Array.prototype.slice.call(document.querySelectorAll('[data-scenario]')).forEach(function (x) {{
          x.setAttribute('aria-pressed', x.getAttribute('data-scenario') === sc.id ? 'true' : 'false');
        }});
        currentId = sc.id;
        lastView = w;
        updateCompare(w, c, b);
        if (typeof history !== 'undefined' && history.replaceState && typeof location !== 'undefined') {{
          history.replaceState(null, '', location.pathname + shareQuery());
        }}
      }}
      function fillPrint(w) {{
        if (!w) return;
        var c = w.card, b = w.bank;
        var aiCard = bySlug[c.aiTopSlug], bestCard = bySlug[c.bestSlug], aiBank = bySlug[b.aiTopSlug], bestBank = bySlug[b.bestSlug];
        var sc = scenarioById(currentId);
        c15SetPr('cond', '선택한 상황: ' + (sc ? sc.label : '') + ' · ' + cardCond(c.input) + ' + ' + bankCond(b.input));
        c15SetPr('aiCardName', aiCard.name); c15SetPr('aiCardNet', won(c.aiTopNet));
        c15SetPr('bestCardName', bestCard.name); c15SetPr('bestCardNet', won(c.bestNet));
        c15SetPr('aiBankName', aiBank.name); c15SetPr('aiBankNet', won(b.aiTopNet));
        c15SetPr('bestBankName', bestBank.name); c15SetPr('bestBankNet', won(b.bestNet));
        c15SetPr('aiTotal', won(w.aiTotal)); c15SetPr('bestTotal', won(w.bestTotal)); c15SetPr('totalDiff', signed(w.diff));
        c15SetPr('printedAt', c15Now());
      }}
      c15BindActions(function () {{
        if (typeof location === 'undefined') return '';
        return location.origin + location.pathname + shareQuery();
      }}, function () {{ fillPrint(lastView); }});
      Array.prototype.slice.call(document.querySelectorAll('[data-scenario]')).forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          currentId = btn.getAttribute('data-scenario');
          render();
          flashCond();
        }});
      }});
      Array.prototype.slice.call(document.querySelectorAll('[data-cur-card]')).forEach(function (sel) {{
        sel.addEventListener('change', function () {{ render(); flashCond(); }});
      }});
      Array.prototype.slice.call(document.querySelectorAll('[data-cur-bank]')).forEach(function (sel) {{
        sel.addEventListener('change', function () {{ render(); flashCond(); }});
      }});
      Array.prototype.slice.call(document.querySelectorAll('[data-act="restore-scenario"]')).forEach(function (b) {{
        b.addEventListener('click', function () {{ currentId = scenarios.length ? scenarios[0].id : 'commute'; render(); flashCond(); }});
      }});
      var saveBtn = document.querySelector('[data-act="save-cond"]');
      if (saveBtn) saveBtn.addEventListener('click', function () {{
        if (!lastView) return;
        var snap = condSnapshot(lastView, lastView.card, lastView.bank);
        savedSet(snap);
        updateCompare(lastView, lastView.card, lastView.bank);
        var msg = document.querySelector('[data-out="condMsg"]');
        if (msg) msg.textContent = '내 조건을 저장했습니다 — 조건을 바꾸면 저장 조건 대비 차이를 표시합니다. (' + snap.cond + ' · AI 오추천 손실액 ' + won(snap.loss) + ')';
      }});
      var overBtn = document.querySelector('[data-act="overwrite-cond"]');
      if (overBtn) overBtn.addEventListener('click', function () {{ if (saveBtn) saveBtn.click(); }});
      var clearBtn = document.querySelector('[data-act="clear-cond"]');
      if (clearBtn) clearBtn.addEventListener('click', function () {{
        savedClear();
        var box = document.querySelector('[data-out="condSaveBox"]');
        if (box) box.hidden = true;
        var msg = document.querySelector('[data-out="condMsg"]');
        if (msg) msg.textContent = '저장한 조건을 지웠습니다.';
      }});
      Array.prototype.slice.call(document.querySelectorAll('[data-act="download-ics"], [data-act="download-ics-top"]')).forEach(function (icsBtn) {{
        icsBtn.addEventListener('click', function () {{
        var m = document.querySelector('[data-out="icsMsg"]');
        try {{
          var el = document.getElementById('ics-data');
          var txt = el ? (el.textContent || '') : '';
          if (!txt) {{ if (m) m.textContent = '알림 일정 데이터를 찾지 못했습니다.'; return; }}
          var crlf = txt.replace(/\\r?\\n/g, '\\r\\n');
          var blob = new Blob([crlf], {{ type: 'text/calendar;charset=utf-8' }});
          var U = window.URL || window.webkitURL;
          var url = U.createObjectURL(blob);
          var a = document.createElement('a');
          a.href = url; a.download = 'genrank-c15-reminders.ics'; a.style.display = 'none';
          document.body.appendChild(a); a.click(); document.body.removeChild(a);
          setTimeout(function () {{ try {{ U.revokeObjectURL(url); }} catch (e) {{}} }}, 4000);
          if (m) m.textContent = '내려받음: genrank-c15-reminders.ics — 프로모션 종료(' + '2026-12-31' + ') + 매주 월요일 09:00 GenRank 새 측정 주 점검 일정 2개(VTODO 없음 · 캘린더 앱에서 열면 등록)';
        }} catch (e) {{
          if (m) m.textContent = '알림 일정 파일을 만들지 못했습니다: ' + (e && e.message ? e.message : 'unknown');
        }}
        }});
      }});
      c15ChecksBind();
      render();
      if (typeof window !== 'undefined') {{
        window.__c15ready = true;
        var le = document.querySelector('[data-out="loadErr"]');
        if (le) le.hidden = true;
      }}
    }} catch (err) {{
      c15Fail(err && err.message ? err.message : '알 수 없는 오류');
    }}
  }}
  if (errorDemo) {{ /* API 오류 데모(?error=1): 배너만 보여 주고 계산하지 않음 */ }} else if (slowMode) setTimeout(start, 3600); else start();
}})();
</script>"""

    return layout(
        site=site,
        title=f"AI 맹점 감사 영수증 — AI 1위 그대로 쓰면 연 {won(wallet_diff)} 손해 · AI 오추천 손실액 영수증",
        description=f"AI 맹점 감사 영수증 — GenRank 측정 주 {site.week} AI 1위를 그대로 쓰면 연 {won(wallet_diff)} 손해. 공식 약관 실측 AI 1위 적중률 카드 {audit['hits']['card']}/{audit['n']}·파킹통장 {audit['hits']['bank']}/{audit['n']}·통합 지갑 {audit['hits']['wallet']}/{audit['n']} (16.7%), AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단 — 과대평가 {audit['overrated']['name']}·숨은 1위 {audit['underrated']['name']}. 12개월 누적 손익·갈아타기 손익분기점 즉시 계산.",
        path="/", prefix="", current="home", body=body, jsonld=jsonld,
    )


# ────────────────────────────── AI 인용 편향 역추적 리포트 (/bias/) ──────────────────────────────

BIAS_EXPORT_JS = r"""
(function () {
  function msg(t) {
    var el = document.querySelector('[data-out="exportMsg"]');
    if (el) el.textContent = t;
  }
  var datasets;
  try {
    datasets = JSON.parse(document.getElementById('export-data').textContent);
  } catch (e) {
    if (window.__c15fail) window.__c15fail('내보내기 데이터를 읽지 못했습니다. 새로고침해 주세요.');
    return;
  }
  function download(key) {
    var ds = datasets[key];
    if (!ds) { msg('내보낼 데이터가 없습니다: ' + key); return; }
    try {
      var text = (ds.bom ? '\ufeff' : '') + ds.text;
      var blob = new Blob([text], { type: ds.mime + ';charset=utf-8' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = ds.filename;
      a.setAttribute('rel', 'noopener');
      a.style.position = 'fixed';
      a.style.left = '-9999px';
      document.body.appendChild(a);
      a.click();
      window.setTimeout(function () {
        try { document.body.removeChild(a); URL.revokeObjectURL(url); } catch (e) {}
      }, 800);
      msg('저장됨: ' + ds.filename + ' (' + ds.rows + '행 · ' + ds.bytes + '바이트)');
    } catch (err) {
      msg('다운로드에 실패했습니다. 브라우저가 파일 저장을 막았습니다 — 다시 시도해 주세요. (' + (err && err.message ? err.message : err) + ')');
    }
  }
  Array.prototype.slice.call(document.querySelectorAll('[data-export]')).forEach(function (btn) {
    btn.addEventListener('click', function () { download(btn.getAttribute('data-export')); });
  });
  Array.prototype.slice.call(document.querySelectorAll('[data-act="retry"]')).forEach(function (b) {
    b.addEventListener('click', function () { if (typeof location !== 'undefined' && location.reload) location.reload(); });
  });
  if (typeof window !== 'undefined') window.__c15ready = true;
})();
"""


def _ratio(a: int, b: int) -> float:
    return (a / b) if b else 0.0


def weekly_changes(site: Site, key: str) -> dict:
    """전주(2026-51 에디션) 대비 이번 주(스냅샷) Top 8 순위·점수 변화와 역전 쌍."""
    cur_rows = site.snapshot["categories"][key]["rankings"]["rankings"][:8]
    prev_top: list[dict] = []
    prev_source = genrank_edition_url(key, site.prev_week) or ""
    if site.prev_scores:
        prev_top = site.prev_scores["categories"][key]["top"]
        prev_source = site.prev_scores.get("meta", {}).get("source_pages", {}).get(key, prev_source)
    prev_by_name = {r["name"]: r for r in prev_top}
    rows = []
    for r in cur_rows:
        p = prev_by_name.get(r["name"])
        rank_cur = r["rank"]
        score_cur = round(r["score"], 1)
        rank_prev = p["rank"] if p else None
        score_prev = p["score"] if p else None
        rank_delta = (rank_prev - rank_cur) if (p and rank_prev is not None) else None
        score_delta = round(score_cur - score_prev, 1) if (p and score_prev is not None) else None
        rows.append({
            "name": r["name"], "rank_cur": rank_cur, "score_cur": score_cur,
            "rank_prev": rank_prev, "score_prev": score_prev,
            "rank_delta": rank_delta, "score_delta": score_delta, "reversal": "",
        })
    cur_by_name = {r["name"]: r for r in cur_rows}
    reversals = []
    seen: set[tuple] = set()
    for row in rows:
        if not row["rank_delta"] or row["rank_delta"] <= 0 or row["rank_prev"] is None:
            continue
        overtaken = next((p for p in prev_top if p["rank"] == row["rank_cur"]), None)
        if not overtaken:
            continue
        o_cur = cur_by_name.get(overtaken["name"])
        if not o_cur or o_cur["rank"] != row["rank_prev"]:
            continue
        pair_key = tuple(sorted([row["name"], overtaken["name"]]))
        if pair_key in seen:
            continue
        seen.add(pair_key)
        lo, hi = sorted([row["rank_cur"], row["rank_prev"]])
        note = "1위 역전" if lo == 1 else f"{lo}·{hi}위 역전"
        reversals.append({
            "up": row["name"], "down": overtaken["name"], "note": note,
            "up_rank_prev": row["rank_prev"], "up_rank_cur": row["rank_cur"],
            "down_rank_prev": overtaken["rank"], "down_rank_cur": o_cur["rank"],
            "up_score_prev": row["score_prev"], "up_score_cur": row["score_cur"],
            "down_score_prev": overtaken["score"], "down_score_cur": round(o_cur["score"], 1),
        })
        row["reversal"] = note
        for rr in rows:
            if rr["name"] == overtaken["name"]:
                rr["reversal"] = note
    return {
        "key": key, "label": CATEGORY_LABEL[key], "rows": rows, "reversals": reversals,
        "prev_edition": site.prev_edition, "cur_edition": site.edition,
        "prev_source": prev_source,
        "prev_edition_url": genrank_edition_url(key, site.prev_week),
        "cur_edition_url": genrank_edition_url(key, site.week),
    }


def question_model(site: Site, key: str) -> list[dict]:
    out = []
    for q in site.category(key)["questions"]:
        rk = q.get("rank") or {}
        est = q.get("estimates") or []
        top_models = [model_label(x.get("model_id", "")) for x in est if x.get("rank") == 1]
        qtype = classify_question(q["text"])
        out.append({
            "category": key, "category_label": CATEGORY_LABEL[key],
            "id": q.get("id"), "slug": q["slug"], "text": q["text"],
            "type": qtype, "type_label": QUESTION_TYPE_LABEL[qtype],
            "status": q.get("status") or "active",
            "intent": q.get("intent") or "",
            "rank_score": rk.get("score"),
            "search_component": rk.get("search_component"),
            "estimate_component": rk.get("estimate_component"),
            "weeks_measured": q.get("weeks_measured"),
            "first_measured_week": q.get("first_measured_week") or "",
            "genrank_url": genrank_question_url(q["slug"]),
            "top_models": top_models,
        })
    return out


def question_type_summary(questions: list[dict]) -> list[dict]:
    active = [q for q in questions if q["status"] == "active"]
    total = len(active)
    out = []
    for code in QUESTION_TYPE_ORDER:
        items = [q for q in active if q["type"] == code]
        out.append({
            "code": code, "label": QUESTION_TYPE_LABEL[code],
            "count": len(items),
            "pct": round(len(items) / total * 100, 1) if total else 0.0,
            "cards": sum(1 for q in items if q["category"] == "services-financial-creditcards"),
            "banks": sum(1 for q in items if q["category"] == "services-financial-banks"),
            "examples": [q["text"] for q in items[:2]],
        })
    return out


def bias_report(site: Site) -> dict:
    """ /bias/ 페이지와 CSV/JSON 내보내기용 데이터 모델. """
    categories: dict[str, dict] = {}
    domains: list[dict] = []
    questions: list[dict] = []
    weekly: dict[str, dict] = {}
    for key in CATEGORY_KEYS:
        cm = site.cite[key]
        ratio = _ratio(cm["naver"], cm["official"])
        ed_url = genrank_edition_url(key, site.week) or genrank_category_url(key)
        categories[key] = {
            "key": key, "label": CATEGORY_LABEL[key], "short": CATEGORY_SHORT[key],
            "asked": cm["asked"], "cited": cm["cited"], "models": cm["models"],
            "total": cm["total"], "official": cm["official"], "naver": cm["naver"],
            "public": cm["public"], "other": cm["other"],
            "official_pct": round(cm["official"] / cm["total"] * 100, 1) if cm["total"] else 0.0,
            "naver_pct": round(cm["naver"] / cm["total"] * 100, 1) if cm["total"] else 0.0,
            "ratio": round(ratio, 2),
            "top_domain": cm["top_domain"]["domain"] if cm["top_domain"] else "",
            "top_domain_responses": cm["top_domain"]["responses"] if cm["top_domain"] else 0,
            "official_domains": [{"domain": r["domain"], "responses": r["responses"]} for r in cm["official_domains"]],
            "domain_count": len(cm["rows"]),
            "genrank_category_url": genrank_category_url(key),
            "genrank_edition_url": ed_url,
            "genrank_prev_edition_url": genrank_edition_url(key, site.prev_week) or "",
        }
        for i, r in enumerate(cm["rows"], 1):
            top = r["urls"][0] if r.get("urls") else None
            domains.append({
                "domain_rank": i, "category": key, "category_label": CATEGORY_LABEL[key],
                "domain": r["domain"], "genrank_type": r["type"] or "",
                "genrank_type_label": TYPE_KO.get(r["type"] or "", "기타"),
                "bucket": r["bucket"], "bucket_label": r["bucket_label"],
                "is_official": "예" if r["bucket"] == "official" else "아니오",
                "is_official_bool": r["bucket"] == "official",
                "is_naver": "예" if r["bucket"] == "naver" else "아니오",
                "is_naver_bool": r["bucket"] == "naver",
                "responses": r["responses"], "questions": r["questions"], "models": r["models"],
                "top_url": top["url"] if top else "",
                "top_url_title": (top.get("title") or "") if top else "",
                "genrank_source_url": ed_url,
                "genrank_category_url": genrank_category_url(key),
            })
        questions.extend(question_model(site, key))
        weekly[key] = weekly_changes(site, key)

    qtypes = question_type_summary(questions)
    by_code = {t["code"]: t for t in qtypes}
    active_q = [q for q in questions if q["status"] == "active"]
    summary = {
        "cards_ratio": categories["services-financial-creditcards"]["ratio"],
        "banks_ratio": categories["services-financial-banks"]["ratio"],
        "cards_official_pct": categories["services-financial-creditcards"]["official_pct"],
        "cards_naver_pct": categories["services-financial-creditcards"]["naver_pct"],
        "banks_official_pct": categories["services-financial-banks"]["official_pct"],
        "banks_naver_pct": categories["services-financial-banks"]["naver_pct"],
        "active_questions": len(active_q),
        "retired_questions": len(questions) - len(active_q),
        "conditional_count": by_code["conditional"]["count"],
        "conditional_pct": by_code["conditional"]["pct"],
        "fee_benefit_count": by_code["fee_benefit"]["count"],
        "general_count": by_code["general"]["count"],
        "comparison_count": by_code["comparison"]["count"],
        "domain_rows": len(domains),
    }
    return {
        "meta": {
            "site": SITE_NAME, "week_start": site.week, "previous_week": site.prev_week,
            "edition": site.edition, "previous_edition": site.prev_edition,
            "verified_on": site.verified_on, "fetched_at": site.fetched_at,
            "source": "GenRank.com API v2 rankings·questions·citations + GenRank.com 공개 에디션 페이지(전주 점수)",
            "genrank_category_urls": {k: genrank_category_url(k) for k in CATEGORY_KEYS},
            "genrank_edition_urls": {k: genrank_edition_url(k, site.week) for k in CATEGORY_KEYS},
            "genrank_prev_edition_urls": {k: genrank_edition_url(k, site.prev_week) for k in CATEGORY_KEYS},
        },
        "summary": summary,
        "categories": categories,
        "domains": domains,
        "questions": questions,
        "question_types": qtypes,
        "weekly": weekly,
        "ai_audit": calc.ai_audit(site.cards, site.banks, MINI_SCENARIOS),
    }


def build_export_datasets(report: dict) -> dict:
    """CSV 3종 + 전체 JSON. 모두 빌드 시점에 문자열로 정제해 /bias/ 내보내기 버튼이 그대로 저장한다."""
    week = report["meta"]["week_start"]
    dom_headers = ["category", "category_label", "domain_rank", "domain", "genrank_type", "bucket",
                   "bucket_label", "is_official", "is_naver", "responses", "questions", "models",
                   "top_url", "top_url_title", "genrank_source_url", "week_start"]
    dom_rows = [[
        d["category"], d["category_label"], d["domain_rank"], d["domain"], d["genrank_type"],
        d["bucket"], d["bucket_label"], d["is_official"], d["is_naver"], d["responses"],
        d["questions"], d["models"], d["top_url"], d["top_url_title"], d["genrank_source_url"], week,
    ] for d in report["domains"]]
    q_headers = ["category", "category_label", "type", "type_label", "status", "question_slug",
                 "question_text", "rank_score", "search_component", "estimate_component", "intent",
                 "weeks_measured", "first_measured_week", "top_estimate_models", "genrank_url"]
    q_rows = [[
        q["category"], q["category_label"], q["type"], q["type_label"], q["status"], q["slug"],
        q["text"], q["rank_score"], q["search_component"], q["estimate_component"], q["intent"],
        q["weeks_measured"], q["first_measured_week"], "; ".join(q["top_models"]), q["genrank_url"],
    ] for q in report["questions"]]
    w_headers = ["category", "category_label", "brand", "rank_prev", "rank_cur", "rank_delta",
                 "score_prev", "score_cur", "score_delta", "reversal_note"]
    w_rows = []
    for key in CATEGORY_KEYS:
        for r in report["weekly"][key]["rows"]:
            w_rows.append([key, CATEGORY_LABEL[key], r["name"], r["rank_prev"], r["rank_cur"],
                           r["rank_delta"], r["score_prev"], r["score_cur"], r["score_delta"],
                           r["reversal"]])

    aud = report.get("ai_audit") or {}
    a_headers = ["kind", "slug", "name", "ai_rank", "cond_rank_commute", "cond_rank_travel",
                 "cond_rank_parking", "cond_rank_firstcard", "avg_cond_rank", "gap_avg_minus_ai",
                 "abs_gap", "best_count"]
    a_rows = []
    for p in aud.get("products", []):
        cr = list(p.get("condRanks", [])) + [""] * 4
        a_rows.append([
            p["kind"], p["slug"], p["name"], p["aiRank"], cr[0], cr[1], cr[2], cr[3],
            f"{p['avgRank']:.2f}", f"{p['gap']:+.2f}", f"{p['absGap']:.2f}", p["bestCount"],
        ])

    def pack(filename: str, mime: str, text: str, rows: int, bom: bool) -> dict:
        return {"filename": filename, "mime": mime, "text": text, "rows": rows,
                "bytes": len(text.encode("utf-8")), "bom": bom}

    json_text = json.dumps(report, ensure_ascii=False, indent=1)
    return {
        "json": pack(f"genrank-c15-bias-report-{week}.json", "application/json", json_text,
                     len(dom_rows) + len(q_rows) + len(w_rows) + len(a_rows), False),
        "csv-domains": pack(f"genrank-c15-citation-domains-{week}.csv", "text/csv",
                            to_csv(dom_headers, dom_rows), len(dom_rows), True),
        "csv-questions": pack(f"genrank-c15-questions-{week}.csv", "text/csv",
                              to_csv(q_headers, q_rows), len(q_rows), True),
        "csv-weekly": pack(f"genrank-c15-weekly-change-{week}.csv", "text/csv",
                           to_csv(w_headers, w_rows), len(w_rows), True),
        "csv-audit": pack(f"genrank-c15-ai-audit-{week}.csv", "text/csv",
                          to_csv(a_headers, a_rows), len(a_rows), True),
    }


def render_bias_page(site: Site) -> str:
    rep = bias_report(site)
    dsets = build_export_datasets(rep)
    audit = rep["ai_audit"]
    audit_f = audit_facts(site, audit, site.cite["services-financial-creditcards"], site.cite["services-financial-banks"])
    prefix = "../"
    meta = rep["meta"]
    cc = rep["categories"]["services-financial-creditcards"]
    bb = rep["categories"]["services-financial-banks"]
    qt = rep["question_types"]
    by_code = {t["code"]: t for t in qt}
    wk = rep["weekly"]
    bank_revs = wk["services-financial-banks"]["reversals"]
    card_revs = wk["services-financial-creditcards"]["reversals"]
    bank_rev1 = next((rv for rv in bank_revs if rv["up_rank_cur"] == 1), None)

    def num_g(v) -> str:
        if v is None:
            return "—"
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        return f"{v:g}" if isinstance(v, (int, float)) else str(v)

    def score_txt(v) -> str:
        return "—" if v is None else f"{v:.1f}"

    def signed_score(v) -> str:
        if v is None:
            return "—"
        if v > 0:
            return f"+{v:.1f}"
        if v < 0:
            return f"−{abs(v):.1f}"
        return "0.0"

    def rank_delta_html(delta) -> str:
        if delta is None:
            return "—"
        if delta > 0:
            return f'<span class="delta-plus">▲{delta}</span>'
        if delta < 0:
            return f'<span class="delta-minus">▼{-delta}</span>'
        return '<span class="delta-zero">유지</span>'

    def score_delta_html(d) -> str:
        if d is None:
            return "—"
        cls = "delta-plus" if d > 0 else ("delta-minus" if d < 0 else "delta-zero")
        return f'<span class="{cls}">{signed_score(d)}</span>'

    def reversal_sentence(rv: dict) -> str:
        up_change = signed_score(rv["up_score_cur"] - rv["up_score_prev"])
        down_change = signed_score(rv["down_score_cur"] - rv["down_score_prev"])
        if rv["up_rank_cur"] == 1:
            prev_lead = rv["down_score_prev"] - rv["up_score_prev"]
            cur_lead = rv["up_score_cur"] - rv["down_score_cur"]
            swing = prev_lead + cur_lead
            return (
                f"<strong>{e(rv['note'])}</strong> — 전주 {e(rv['down'])} {rv['down_score_prev']:.1f}점이 "
                f"{e(rv['up'])} {rv['up_score_prev']:.1f}점을 {prev_lead:.1f}점 앞섰지만, 이번 주 {e(rv['up'])} "
                f"{rv['up_score_cur']:.1f}점({up_change})이 {e(rv['down'])} {rv['down_score_cur']:.1f}점({down_change})을 "
                f"{cur_lead:.1f}점 앞서 {rv['up_rank_prev']}→{rv['up_rank_cur']}위가 됐습니다. 1위 격차가 "
                f"{swing:.1f}점 뒤집혔습니다."
            )
        return (
            f"<strong>{e(rv['note'])}</strong> — {e(rv['up'])} {rv['up_rank_prev']}→{rv['up_rank_cur']}위 "
            f"({rv['up_score_prev']:.1f}→{rv['up_score_cur']:.1f}, {up_change}), "
            f"{e(rv['down'])} {rv['down_rank_prev']}→{rv['down_rank_cur']}위 "
            f"({rv['down_score_prev']:.1f}→{rv['down_score_cur']:.1f}, {down_change})."
        )

    # ── 핵심 발견 4칸 ──
    cond = by_code["conditional"]
    stat_cells = f"""
  <div class="stat-cell">
    <p class="stat-label">신용카드 — AI가 인용한 출처</p>
    <p class="stat-figure"><strong>{cc['ratio']:.1f}배</strong></p>
    <p class="stat-sub">공식 금융사 {cc['official']}건({cc['official_pct']:.1f}%) vs 네이버 블로그·카페 {cc['naver']}건({cc['naver_pct']:.1f}%). 공식 도메인은 {', '.join(d['domain'] for d in cc['official_domains'])}.</p>
    <p class="stat-src small">GenRank.com 원본: {ext_link(cc['genrank_category_url'], '신용카드 순위')} · {ext_link(cc['genrank_edition_url'], f'{site.edition} 신용카드 에디션')} · {ext_link(cc['genrank_prev_edition_url'], f'{site.prev_edition} 전주 에디션')}</p>
  </div>
  <div class="stat-cell">
    <p class="stat-label">은행·뱅킹 — AI가 인용한 출처</p>
    <p class="stat-figure"><strong>{bb['ratio']:.1f}배</strong></p>
    <p class="stat-sub">공식 금융사 {bb['official']}건({bb['official_pct']:.1f}%) vs 네이버 블로그·카페 {bb['naver']}건({bb['naver_pct']:.1f}%). 공식 도메인은 {', '.join(d['domain'] for d in bb['official_domains'])}.</p>
    <p class="stat-src small">GenRank.com 원본: {ext_link(bb['genrank_category_url'], '은행 및 뱅킹 순위')} · {ext_link(bb['genrank_edition_url'], f'{site.edition} 은행 에디션')} · {ext_link(bb['genrank_prev_edition_url'], f'{site.prev_edition} 전주 에디션')}</p>
  </div>
  <div class="stat-cell">
    <p class="stat-label">활성 질문 {rep['summary']['active_questions']}개 유형</p>
    <p class="stat-figure"><strong>조건별 {cond['count']}개 · {cond['pct']:.1f}%</strong></p>
    <p class="stat-sub">일반 추천 {by_code['general']['count']} · 수수료·혜택 {by_code['fee_benefit']['count']} · 비교 {by_code['comparison']['count']}. 절반 넘는 질문이 조건별 추천인데 AI의 공식 인용은 블로그의 절반 수준입니다.</p>
    <p class="stat-src small">질문별 GenRank.com 링크: <a href="#question-analysis">질문 전수 표</a> · {ext_link(cc['genrank_category_url'], '신용카드 순위')} · {ext_link(bb['genrank_category_url'], '은행 순위')}</p>
  </div>
  <div class="stat-cell">
    <p class="stat-label">전주({meta['previous_week']} → {meta['week_start']}) 1위 역전</p>
    <p class="stat-figure"><strong>{e(bank_rev1['up']) if bank_rev1 else '변동 없음'} {bank_rev1['up_rank_prev'] if bank_rev1 else ''}→{bank_rev1['up_rank_cur'] if bank_rev1 else ''}위</strong></p>
    <p class="stat-sub">{f"{e(bank_rev1['down'])} {bank_rev1['down_rank_prev']}→{bank_rev1['down_rank_cur']}위 · {bank_rev1['up_score_prev']:.1f}→{bank_rev1['up_score_cur']:.1f}({signed_score(bank_rev1['up_score_cur'] - bank_rev1['up_score_prev'])}) vs {bank_rev1['down_score_prev']:.1f}→{bank_rev1['down_score_cur']:.1f}({signed_score(bank_rev1['down_score_cur'] - bank_rev1['down_score_prev'])})" if bank_rev1 else "전주와 1위가 같습니다."}</p>
    <p class="stat-src small">GenRank.com 원본: {ext_link(bb['genrank_edition_url'], f'{site.edition} 은행 에디션')} · {ext_link(bb['genrank_prev_edition_url'], f'{site.prev_edition} 전주 에디션')}</p>
  </div>"""

    # ── 공식 금융사 vs 네이버 블로그·카페 배율 비교표 ──
    def naver_breakdown(key: str) -> str:
        out = []
        for dom in ("blog.naver.com", "cafe.naver.com"):
            r = next((x for x in rep["domains"] if x["category"] == key and x["domain"] == dom), None)
            if r:
                out.append(f"{dom} {r['responses']}건")
        return " · ".join(out) or "해당 없음"

    def ratio_row(cat: dict) -> str:
        off_txt = " · ".join(f"{d['domain']} {d['responses']}건" for d in cat["official_domains"]) or "없음"
        return f"""
      <tr>
        <td><strong>{e(cat['label'])}</strong></td>
        <td class="num">{cat['asked']}개 ({cat['cited']})</td>
        <td class="num">{cat['total']}건</td>
        <td class="pct-cell">{cat['official']}건 · {cat['official_pct']:.1f}%<span class="cell-sub">{e(off_txt)}</span></td>
        <td class="pct-cell">{cat['naver']}건 · {cat['naver_pct']:.1f}%<span class="cell-sub">{e(naver_breakdown(cat['key']))}</span></td>
        <td class="num"><strong class="delta-minus">{cat['ratio']:.1f}배</strong></td>
        <td>{e(cat['top_domain'])} {cat['top_domain_responses']}건</td>
        <td><a href="{e(cat['genrank_edition_url'])}" target="_blank" rel="noopener">GenRank.com {e(site.edition)} {e(cat['short'])}</a></td>
      </tr>"""

    ratio_table = f"""
<div class="table-scroll">
  <table class="data-table">
    <thead><tr>
      <th>카테고리</th><th>AI 응답(인용)</th><th>상위 {cc['domain_count']}개 도메인 인용 합계</th><th>공식 금융사 인용 (도메인별)</th><th>네이버 블로그·카페 인용</th><th>배율 (네이버÷공식)</th><th>최다 인용 도메인</th><th>GenRank.com 출처</th>
    </tr></thead>
    <tbody>{ratio_row(cc)}{ratio_row(bb)}
    </tbody>
  </table>
</div>
<p class="small muted">한 응답이 여러 도메인을 인용하면 각각 집계되므로 도메인 인용 합계는 '출처를 인용한 응답 수'보다 큽니다. 공식 금융사 사이트는 도메인 이름으로 직접 분류했습니다(GenRank citations API의 type 분류에서는 <code>other</code>). 공공기관({cc['public'] + bb['public']}건, fsc.go.kr)은 공식 금융사에 넣지 않았습니다.</p>"""

    # ── 전 도메인 표 ──
    def domains_table(key: str) -> str:
        cat = rep["categories"][key]
        trs = []
        for d in [x for x in rep["domains"] if x["category"] == key]:
            if d["is_official_bool"]:
                bucket_html = f'<span class="tag tag--ai1">{e(d["bucket_label"])}</span>'
                official_tag = '<span class="tag tag--best">공식</span>'
            elif d["is_naver_bool"]:
                bucket_html = f'<span class="tag tag--warn">{e(d["bucket_label"])}</span>'
                official_tag = '<span class="tag tag--muted">비공식</span>'
            else:
                bucket_html = e(d["bucket_label"])
                official_tag = '<span class="tag tag--muted">비공식</span>'
            if d["top_url"]:
                url_cell = (
                    f'<a href="{e(d["top_url"])}" target="_blank" rel="noopener" '
                    f'title="{e(d["top_url_title"] or d["top_url"])}">{e(d["top_url_title"] or d["top_url"])}</a>'
                )
            else:
                url_cell = "—"
            trs.append(
                f'<tr>'
                f'<td class="num">{d["domain_rank"]:02d}</td>'
                f'<td class="domain-cell"><strong>{e(d["domain"])}</strong><span class="cell-sub">GenRank type: {e(d["genrank_type_label"])}</span></td>'
                f'<td>{bucket_html}</td>'
                f'<td>{official_tag}</td>'
                f'<td class="num">{d["responses"]}</td>'
                f'<td class="num">{d["questions"]}</td>'
                f'<td class="num">{d["models"]}</td>'
                f'<td class="url-cell">{url_cell}</td>'
                f'<td><a href="{e(d["genrank_source_url"])}" target="_blank" rel="noopener" title="{e(cat["label"])} {e(site.edition)} 에디션">GenRank.com {e(site.edition)}</a></td>'
                f'</tr>'
            )
        return f"""
<div class="paper">
  <div class="paper-head"><span>{e(cat['label'])} — 인용 도메인 {cat['domain_count']}개 전수</span><span>GenRank citations API · 측정 주 {e(site.week)} · 공식 {cat['official']}건 / 블로그·카페 {cat['naver']}건 / 합계 {cat['total']}건</span></div>
  <div class="table-scroll">
    <table class="data-table">
      <thead><tr><th>#</th><th>도메인</th><th>구분</th><th>공식 여부</th><th>인용 응답</th><th>질문</th><th>모델</th><th>대표 인용 원문</th><th>출처 (GenRank.com)</th></tr></thead>
      <tbody>{''.join(trs)}</tbody>
    </table>
  </div>
</div>"""

    # ── 질문 유형 요약 + 전수 표 ──
    def qtype_row(t: dict) -> str:
        ex = " / ".join(f"'{x}'" for x in t["examples"]) if t["examples"] else "해당 없음 — GenRank 활성 질문 {rep['summary']['active_questions']}개에 두 상품을 직접 비교하는 질문이 없습니다"
        return (
            f'<tr><td><strong>{e(t["label"])}</strong></td><td class="num">{t["count"]}개</td>'
            f'<td class="num">{t["pct"]:.1f}%</td><td class="num">{t["cards"]}</td><td class="num">{t["banks"]}</td>'
            f'<td class="small">{e(ex)}</td></tr>'
        )

    qtype_table = f"""
<div class="table-scroll">
  <table class="data-table">
    <thead><tr><th>질문 유형</th><th>활성 질문 수</th><th>비율</th><th>신용카드</th><th>은행·뱅킹</th><th>예시 질문</th></tr></thead>
    <tbody>{''.join(qtype_row(t) for t in qt)}
      <tr><td><strong>합계</strong></td><td class="num">{rep['summary']['active_questions']}개</td><td class="num">100.0%</td><td class="num">{sum(1 for q in rep['questions'] if q['category'] == 'services-financial-creditcards' and q['status'] == 'active')}</td><td class="num">{sum(1 for q in rep['questions'] if q['category'] == 'services-financial-banks' and q['status'] == 'active')}</td><td class="small">은퇴(retired) 질문 {rep['summary']['retired_questions']}개는 아래 접기 참고</td></tr>
    </tbody>
  </table>
</div>"""

    def questions_table(key: str, status: str = "active") -> str:
        qs = [q for q in rep["questions"] if q["category"] == key and q["status"] == status]
        trs = []
        for q in qs:
            models = ", ".join(q["top_models"]) if q["top_models"] else "—"
            trs.append(
                f'<tr>'
                f'<td><span class="tag tag--muted">{e(q["type_label"])}</span></td>'
                f'<td class="q-cell"><a href="../q/{e(q["slug"])}/">{e(q["text"])}</a> '
                f'<a class="small gr-inline" href="{e(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com</a></td>'
                f'<td class="num">{num_g(q["rank_score"])}</td>'
                f'<td>{e(q["intent"] or "—")}</td>'
                f'<td class="num">{q["weeks_measured"] if q["weeks_measured"] is not None else "—"}</td>'
                f'<td class="num">{e(q["first_measured_week"] or "—")}</td>'
                f'<td class="small">{e(models)}</td>'
                f'</tr>'
            )
        return (
            '<div class="table-scroll"><table class="data-table q-table">'
            '<thead><tr><th>유형</th><th>질문 (GenRank 질문 페이지 링크)</th><th>질문 랭킹 점수</th><th>GenRank intent</th><th>측정 주 수</th><th>첫 측정 주</th><th>1위 추정 모델</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>'
        )

    # ── 주간 변화 표 ──
    slug_by_name = {r["name"]: r["slug"] for k in CATEGORY_KEYS
                    for r in site.snapshot["categories"][k]["rankings"]["rankings"]}

    def weekly_table(key: str) -> str:
        w = wk[key]
        ed_link = ext_link(w["cur_edition_url"], f"GenRank.com {w['cur_edition']}") if w.get("cur_edition_url") else ""
        trs = []
        for r in w["rows"]:
            slug = slug_by_name.get(r["name"])
            brand_url = genrank_brand_url(slug) if slug else (w.get("cur_edition_url") or "")
            rev = f'<span class="tag tag--warn">{e(r["reversal"])}</span>' if r["reversal"] else "—"
            trs.append(
                f'<tr>'
                f'<td>{gr_name_link(brand_url, r["name"])}<span class="cell-sub">{ed_link} 에디션</span></td>'
                f'<td class="num">{r["rank_prev"] if r["rank_prev"] is not None else "—"}</td>'
                f'<td class="num">{r["rank_cur"]}</td>'
                f'<td class="num">{rank_delta_html(r["rank_delta"])}</td>'
                f'<td class="num">{score_txt(r["score_prev"])}</td>'
                f'<td class="num">{score_txt(r["score_cur"])}</td>'
                f'<td class="num">{score_delta_html(r["score_delta"])}</td>'
                f'<td>{rev}</td>'
                f'</tr>'
            )
        return f"""
<div class="table-scroll">
  <table class="data-table">
    <thead><tr><th>브랜드</th><th>{e(w['prev_edition'])} ({e(meta['previous_week'])}) 순위</th><th>{e(w['cur_edition'])} ({e(meta['week_start'])}) 순위</th><th>순위 변동</th><th>전주 점수</th><th>이번 주 점수</th><th>점수 증감</th><th>역전 여부</th></tr></thead>
    <tbody>{''.join(trs)}
    </tbody>
  </table>
</div>
<p class="small muted">전주 점수 출처: <a href="{e(w['prev_source'])}" target="_blank" rel="noopener">GenRank.com {e(w['prev_edition'])} {e(w['label'])} 에디션</a>(2026-12-22 열람) · 이번 주 순위·점수: GenRank API v2(측정 주 {e(site.week)}).</p>"""

    rev_items = []
    for rv in card_revs + bank_revs:
        rev_items.append(f"<li>{reversal_sentence(rv)}</li>")
    for key in CATEGORY_KEYS:
        w = wk[key]
        top1 = w["rows"][0] if w["rows"] else None
        if top1 and not any(rv["up"] == top1["name"] for rv in w["reversals"]) and top1["score_delta"] is not None:
            rev_items.append(
                f"<li><strong>{e(w['label'])} 1위 유지</strong> — {e(top1['name'])} {top1['score_prev']:.1f}→{top1['score_cur']:.1f} "
                f"({signed_score(top1['score_delta'])})로 1위를 지켰습니다.</li>"
            )
    bank_rows = wk["services-financial-banks"]["rows"][:6]
    ups = [r for r in bank_rows if r["score_delta"] is not None and r["score_delta"] > 0]
    downs = [r for r in bank_rows if r["score_delta"] is not None and r["score_delta"] < 0]
    method_note = ""
    if site.prev_scores:
        method_note = site.prev_scores.get("meta", {}).get("methodology_note", "")
    rev_callout = f"""
<div class="cite-guide">
  <strong>주간 변화에서 읽는 법</strong>
  <ul class="rev-list">{''.join(rev_items)}</ul>
  <p class="small muted">이번 주(2026-52 에디션)는 방법론 v7.2, 전주(2026-51 에디션)는 v7.1입니다. 은행 상위 6개 중 {len(ups)}개 점수가 올랐고 {len(downs)}개가 내렸습니다 — 점수 증감에는 방법론 변경 영향이 섞여 있으므로 순위 변동과 함께 해석해야 합니다. {e(method_note)}</p>
</div>"""

    # ── 내보내기 버튼 ──
    week_rows = sum(len(wk[k]["rows"]) for k in CATEGORY_KEYS)
    export_buttons = f"""
<div class="export-bar" role="group" aria-label="정제 데이터 내보내기">
  <button type="button" class="btn btn--primary btn--sm" data-export="json">전체 리포트 JSON (.json)</button>
  <button type="button" class="btn btn--secondary btn--sm" data-export="csv-domains">도메인 인용 표 CSV ({len(rep['domains'])}행)</button>
  <button type="button" class="btn btn--secondary btn--sm" data-export="csv-questions">질문 분석 CSV ({len(rep['questions'])}행)</button>
  <button type="button" class="btn btn--secondary btn--sm" data-export="csv-weekly">주간 변동 CSV ({week_rows}행)</button>
  <button type="button" class="btn btn--secondary btn--sm" data-export="csv-audit">AI 맹점 갭 표 CSV ({len(audit['products'])}상품)</button>
  <p class="export-msg small muted" data-out="exportMsg" role="status" aria-live="polite">버튼을 누르면 이 페이지를 만든 정제 데이터를 그대로 내려받습니다 — 도메인 {len(rep['domains'])}행 · 질문 {len(rep['questions'])}행 · 주간 변동 {week_rows}행 · AI 맹점 갭 {len(audit['products'])}행 · UTF-8(BOM) CSV / JSON.</p>
</div>"""

    jsonld = [
        {"@context": "https://schema.org", "@type": "WebPage",
         "name": "근거 데이터 — AI가 1위를 만든 출처와 주간 변동 (2026-51 → 2026-52)",
         "url": SITE_URL + "/bias/", "inLanguage": "ko-KR",
         "image": SITE_URL + "/og/og-bias.png",
         "description": "GenRank citations·questions·rankings API v2 전수 분석으로 AI가 공식 금융사보다 네이버 블로그·카페를 2.0~2.1배 더 인용하는 사실, 질문 15개 유형, 전주 대비 순위·점수 변화를 보여주는 보조 근거 자료",
         "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "근거 데이터 (AI 인용 편향 역추적)", "item": SITE_URL + "/bias/"},
        ]},
        {"@context": "https://schema.org", "@type": "Dataset",
         "name": f"AI 1위 적중 성적표·12개 상품 AI 맹점 갭 ({site.week})",
         "description": audit_f["combined"] + " " + audit_f["gapLine"],
         "url": SITE_URL + "/bias/#ai-audit",
         "image": SITE_URL + "/og/og-bias.png",
         "inLanguage": "ko-KR", "isAccessibleForFree": True,
         "temporalCoverage": site.week, "dateModified": site.verified_on,
         "creator": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL + "/"},
         "isBasedOn": [{"@type": "Dataset", "name": f"GenRank.com {CATEGORY_LABEL[k]} 순위 ({site.week})",
                        "url": genrank_category_url(k)} for k in CATEGORY_KEYS],
         "variableMeasured": [
             f"AI 1위 적중률 — 카드 {audit['hits']['card']}/{audit['n']}·파킹통장 {audit['hits']['bank']}/{audit['n']}·통합 지갑 {audit['hits']['wallet']}/{audit['n']}",
             f"AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단",
             f"평균 연 AI 오추천 손실액 {won(audit['loss']['avg'])}",
         ],
         "distribution": [{"@type": "DataDownload", "name": "AI 맹점 갭 표 CSV (12상품)",
                           "contentUrl": SITE_URL + "/bias/", "encodingFormat": "text/csv"}]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">근거 데이터 · 주간 변동·출처 · GENRANK 측정 주 {e(site.week)} · 전주 {e(site.prev_week)} · 출처: GenRank.com</p>
    <h1>근거 데이터 — AI는 어디를 읽고 1위를 골랐나</h1>
    <p class="lede">이 페이지는 표지의 <strong>「AI 오추천 손실액 영수증」</strong>을 뒷받침하는 <strong>보조 근거 자료</strong>입니다 — 핵심 결론(내 지갑에서 빠져나가는 연 손실액과 갈아타기 손익분기점)은 <a href="{prefix}#loss-receipt">표지의 영수증</a>에서 바로 볼 수 있습니다. 여기에는 GenRank AI가 어떤 출처를 인용해 금융 1위를 만들었는지(인용 편향 역추적), GenRank citations·questions·rankings API v2 응답(측정 주 {e(site.week)}) 전수와 전주({e(site.prev_week)}) 대비 변화를 숫자 그대로 정리했습니다.</p>
    <p class="lede">AI 1위가 왜 내 지갑에서 손해로 이어지는지 — 그 원인을 의심해 볼 수 있는 근거입니다. 예: AI가 공식 금융사 인용({cc['official_pct']:.1f}%/{bb['official_pct']:.1f}%)보다 네이버 블로그·카페 인용({cc['naver_pct']:.1f}%/{bb['naver_pct']:.1f}%)을 {cc['ratio']:.1f}배/{bb['ratio']:.1f}배 더 많이 읽었고, 전주 대비 은행 1위가 바뀌었습니다.</p>
    <p class="meta-line">데이터: {ext_link(genrank_category_url('services-financial-creditcards'), 'GenRank.com 신용카드')} · {ext_link(genrank_category_url('services-financial-banks'), 'GenRank.com 은행 및 뱅킹')} · {ext_link(cc['genrank_edition_url'], f'GenRank.com {site.edition} 에디션')} · {ext_link(cc['genrank_prev_edition_url'], f'GenRank.com {site.prev_edition} 에디션')} (측정 주 {e(site.week)} / 전주 {e(site.prev_week)}) · 공식 약관 확인일 {e(site.verified_on)} · <a href="#genrank-links">GenRank.com 딥링크 매핑 표 ↓</a></p>
    {export_buttons}
  </div>
</section>

<section class="section" id="genrank-links">
  <div class="wrap">
    <div class="section-head">
      <h2>GenRank.com 딥링크 매핑 — API v2 엔드포인트 ↔ 공개 페이지 (측정 주 {e(site.week)})</h2>
      <span class="src">데이터 블록마다 해당 GenRank.com 공개 페이지로 바로 연결 · 출처: GenRank.com</span>
    </div>
    {genrank_links_table_html(site, prefix)}
  </div>
</section>

<section class="section" id="findings">
  <div class="wrap">
    <div class="section-head">
      <h2>핵심 발견 4가지 — 숫자 요약</h2>
      <span class="src">GenRank citations·questions API · 측정 주 <strong>{e(site.week)}</strong></span>
    </div>
    <div class="stat-grid">{stat_cells}
    </div>
  </div>
</section>

<section class="section" id="citation-bias">
  <div class="wrap">
    <div class="section-head">
      <h2>공식 금융사 vs 네이버 블로그·카페 — AI 인용 배율 비교표</h2>
      <span class="src">GenRank citations API · 상위 20개 도메인 · 측정 주 <strong>{e(site.week)}</strong></span>
    </div>
    <div class="paper">
      <div class="paper-head"><span>AI가 1위를 고를 때 읽은 출처</span><span>출처: GenRank.com · 측정 주 {e(site.week)}</span></div>
      {ratio_table}
    </div>
  </div>
</section>

{bias_audit_section(site, audit, audit_f, prefix)}

<section class="section" id="domains">
  <div class="wrap">
    <div class="section-head">
      <h2>전 도메인 인용 표 — 도메인 40개 전수 (신용카드 20 · 은행 20)</h2>
      <span class="src">인용 응답 수 · 공식 여부 · GenRank.com 출처 링크 · 측정 주 <strong>{e(site.week)}</strong></span>
    </div>
    <p class="small muted">도메인 행의 <strong>출처 (GenRank.com)</strong> 링크는 고정 주소인 {e(site.edition)} 에디션 페이지로, <strong>대표 인용 원문</strong>은 AI가 실제로 인용한 페이지로 연결됩니다.</p>
    {domains_table('services-financial-creditcards')}
    {domains_table('services-financial-banks')}
  </div>
</section>

<section class="section" id="question-analysis">
  <div class="wrap">
    <div class="section-head">
      <h2>AI 질문 전수 분석 — 질문 유형별·질문별 랭킹 점수</h2>
      <span class="src">GenRank questions API · 활성 {rep['summary']['active_questions']}개 + 은퇴 {rep['summary']['retired_questions']}개 · 측정 주 <strong>{e(site.week)}</strong></span>
    </div>
    <div class="paper">
      <div class="paper-head"><span>질문 유형 요약 — 활성 질문 {rep['summary']['active_questions']}개</span><span>유형 분류: 질문 문구 키워드 규칙(방법론 절 공개)</span></div>
      {qtype_table}
    </div>
    <div class="paper">
      <div class="paper-head"><span>신용카드 — 활성 질문 {sum(1 for q in rep['questions'] if q['category'] == 'services-financial-creditcards' and q['status'] == 'active')}개 전수</span><span>GenRank.com 질문 페이지 링크 · 측정 주 {e(site.week)}</span></div>
      {questions_table('services-financial-creditcards')}
    </div>
    <div class="paper">
      <div class="paper-head"><span>은행·뱅킹 — 활성 질문 {sum(1 for q in rep['questions'] if q['category'] == 'services-financial-banks' and q['status'] == 'active')}개 전수</span><span>GenRank.com 질문 페이지 링크 · 측정 주 {e(site.week)}</span></div>
      {questions_table('services-financial-banks')}
    </div>
    <details class="assumptions">
      <summary>은퇴(retired) 질문 {rep['summary']['retired_questions']}개 — 참고</summary>
      <div class="body">
        <h3>신용카드</h3>
        {questions_table('services-financial-creditcards', 'retired')}
        <h3>은행·뱅킹</h3>
        {questions_table('services-financial-banks', 'retired')}
      </div>
    </details>
  </div>
</section>

<section class="section" id="weekly-change">
  <div class="wrap">
    <div class="section-head">
      <h2>주간 데이터 변화 — {e(site.prev_week)} → {e(site.week)}</h2>
      <span class="src">{e(site.prev_edition)} → {e(site.edition)} 에디션 · 순위 변동·점수 증감·역전 사례</span>
    </div>
    {rev_callout}
    <div class="paper">
      <div class="paper-head"><span>신용카드 — 상위 8개 순위·점수 변화</span><span>{e(site.prev_edition)} → {e(site.edition)}</span></div>
      {weekly_table('services-financial-creditcards')}
    </div>
    <div class="paper">
      <div class="paper-head"><span>은행·뱅킹 — 상위 8개 순위·점수 변화</span><span>{e(site.prev_edition)} → {e(site.edition)}</span></div>
      {weekly_table('services-financial-banks')}
    </div>
  </div>
</section>

<section class="section" id="method">
  <div class="wrap">
    <div class="section-head">
      <h2>방법론과 한계 — 이 숫자를 어떻게 셌나</h2>
      <span class="src">재현 가능한 규칙 · 데이터 출처 GenRank.com</span>
    </div>
    <dl class="ledger">
      <div class="row"><dt>인용 집계 범위</dt><dd>GenRank citations API가 돌려준 상위 {cc['domain_count']}개 도메인(카테고리별 limit=20, 인용 원문 urls=3). 한 응답이 여러 도메인을 인용하면 각각 집계합니다.</dd></div>
      <div class="row"><dt>공식 금융사 분류</dt><dd>도메인 이름으로 직접 분류합니다 — 카드: {', '.join(d['domain'] for d in cc['official_domains'])} / 은행: {', '.join(d['domain'] for d in bb['official_domains'])}. GenRank의 type 분류에서는 공식 사이트도 <code>other</code>입니다. 공공기관 fsc.go.kr은 따로 셉니다.</dd></div>
      <div class="row"><dt>네이버 블로그·카페</dt><dd><code>blog.naver.com</code> · <code>cafe.naver.com</code> 도메인만 셉니다(네이버 뉴스·검색·포털 제외).</dd></div>
      <div class="row"><dt>질문 유형 규칙</dt><dd>1) 비교(‘vs’·비교·차이·대신) → 2) 조건별 추천(사회초년생·해외여행·전월 실적·항공·마일리지·주유·모임통장·개인사업자·소상공인·환전) → 3) 수수료·혜택(혜택·연회비·금리·이자·수수료·할인·적립) → 4) 일반 추천. 위에서부터 먼저 맞는 규칙을 적용합니다.</dd></div>
      <div class="row"><dt>질문 랭킹 점수</dt><dd>GenRank questions API의 <code>rank.score</code>(0~100)를 그대로 표시합니다. 검색 성분·추정 성분은 비어 있을 수 있어 <code>—</code>로 둡니다.</dd></div>
      <div class="row"><dt>전주 점수</dt><dd>전주({e(site.prev_week)}) 점수는 GenRank.com 공개 {e(site.prev_edition)} 에디션 페이지에서 2026-12-22 열람한 값입니다. 이번 주는 API v2 스냅샷입니다. 방법론이 v7.1 → v7.2로 바뀌어 점수 증감에는 방법론 변화가 섞여 있습니다.</dd></div>
      <div class="row"><dt>한계</dt><dd>citations 응답은 질문별 인용 분해를 제공하지 않아 ‘질문 유형별 인용 비율’은 셀 수 없습니다. 도메인별 인용은 상위 20개 도메인 합계 기준이며 전체 인용을 대표하지 않을 수 있습니다.</dd></div>
    </dl>
    <p class="small muted">데이터 출처: GenRank.com API v2 — <code>GET /api/v2/runs</code>, <code>GET /api/v2/categories/{{slug}}/rankings</code>, <code>/questions</code>, <code>/citations</code> (측정 주 {e(site.week)}) 및 GenRank.com {e(site.prev_edition)} 에디션 공개 페이지. 이 리포트의 정제 데이터는 위 CSV/JSON 버튼으로 그대로 내려받을 수 있습니다.</p>
  </div>
</section>

<section class="section" id="cross-check">
  <div class="wrap">
    <div class="section-head">
      <h2>역추적 다음 단계 — 내 조건 손익과 교차 검산</h2>
      <span class="src">같은 측정 주 · 같은 공식 약관 기준</span>
    </div>
    <p class="lede">AI가 블로그·카페를 2배 더 인용해 만든 1위를 그대로 믿지 말고, 내 소비·예치금 조건에서 공식 약관 숫자로 다시 계산하세요.</p>
    <p class="result-links"><a href="{prefix}#loss-receipt">AI 오추천 손실액 영수증 (표지 핵심 결론)</a><a href="{prefix}card/">카드 오추천 손실액 영수증 — 월 소비 입력으로 AI 1위 대신 내 1위 검산</a><a href="{prefix}bank/">예치금 오추천 손실액 영수증 — 예치금·우대조건으로 세후 이자 검산</a><a href="{prefix}#switch">갈아타기 손익분기점 계산기 — 12개월 누적 순이익 곡선</a></p>
  </div>
</section>

<script id="export-data" type="application/json">{json.dumps(dsets, ensure_ascii=False)}</script>
{early_guard_script()}
<script>{BIAS_EXPORT_JS}</script>"""

    return layout(
        site=site,
        title="근거 데이터 — AI가 1위를 만든 출처와 주간 변동 2026-51→2026-52 | AI 오추천 손실액 영수증",
        description=f"AI 오추천 손실액 영수증 보조 근거 — GenRank {site.week} citations·questions API v2 분석 + 4개 프로필 공식 약관 실측: AI 1위 적중률 카드 {audit['hits']['card']}/{audit['n']}·파킹통장 {audit['hits']['bank']}/{audit['n']}·통합 지갑 {audit['hits']['wallet']}/{audit['n']}, AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단, 과대평가 1위 {audit['overrated']['name']}·숨은 1위 {audit['underrated']['name']}, 공식 {cc['official_pct']:.1f}% vs 블로그·카페 {cc['naver_pct']:.1f}%({cc['ratio']:.1f}배), CSV/JSON.",
        path="/bias/", prefix=prefix, current="bias", body=body, jsonld=jsonld,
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
    sw_card = calc.switch_plan(None, None, None, None, site.cards, site.banks)
    card_be = next((p["m"] for p in sw_card["series"] if p["m"] >= 1 and (p["bestCard"] - p["curCard"]) > 0), None)
    card_be_txt = (
        f"{card_be}개월째부터 흑자 전환 — 12개월 누적 {signed_won(sw_card['cardDiff12'])} "
        f"(AI 1위 {ai_item['display_name']} → 이 조건 1위 {best_item['display_name']})"
        if card_be else f"12개월 안에 회수되지 않음 — 12개월 누적 차이 {signed_won(sw_card['cardDiff12'])}"
    )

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
    <a class="rank" href="{e(it['genrank_url'])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it['display_name'])} {it['rank']}위 보기">{it['rank']:02d}</a>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['display_name'])}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['kind_label'])}</span></span>
  </header>
  <p class="result-meta">GenRank <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it['display_name'])} 순위·점수 보기">{it['score']:.1f}점</a> · <span class="{change_cls}">{e(change)}</span> · {e(it['annual_fee']['display'])} · {e(it['performance']['display'])}</p>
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
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "카드 오추천 손실액 영수증",
         "url": SITE_URL + "/card/", "applicationCategory": "FinanceApplication",
         "operatingSystem": "Any", "inLanguage": "ko-KR",
         "image": SITE_URL + "/og/og-card.png",
         "description": "월 소비 항목을 입력하면 GenRank 신용카드 Top 6의 연 순혜택과 AI 1위 대비 차액, 갈아타기 손익분기점을 계산"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "카드 오추천 손실액 영수증", "item": SITE_URL + "/card/"},
        ]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">신용카드 오추천 손실액 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>카드 오추천 손실액 영수증</h1>
    <p class="lede">월 소비 항목을 입력하면 GenRank 신용카드 Top 6(측정 주 {e(site.week)}) 각각의 예상 연 순혜택(연 혜택 − 연회비)과 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{gr_name_link(ai_item['genrank_url'], ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다. 조건은 주소(URL)에 자동으로 저장됩니다.</p>
    <p class="break-line"><strong>기본 시나리오 손익분기점:</strong> {e(card_be_txt)}</p>
    <p class="state-links small muted" data-state-links>예외 상태 3종 안내: <a href="?empty=1">빈 결과(?empty=1)</a> · <a href="?slow=1">느린 응답(?slow=1)</a> · <a href="?error=1">API 오류(?error=1)</a> — 상황마다 다른 안내와 복구 동작을 보여 줍니다.</p>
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
  var slowMode = false;
  try {{ slowMode = typeof location !== 'undefined' && /[?&]slow=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ slowMode = false; }}
  var errorDemo = false;
  try {{ errorDemo = typeof location !== 'undefined' && /[?&]error=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ errorDemo = false; }}
  function start() {{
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
        history.replaceState(null, '', location.pathname + (emptyDemo ? '?empty=1' : '?' + Calculator.buildCardQuery(out.input)) + location.hash);
      }}
    }}
    // 주소(쿼리스트링)에 저장된 내 조건 복원 (+ ?empty=1 빈 입력 상태 데모)
    var restored = false, invalid = [], emptyDemo = false;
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
      if (/[?&]empty=1(&|$)/.test(String(location.search || ''))) {{
        ['total', 'utility', 'fuel', 'mart', 'convenience', 'overseas'].forEach(function (k) {{
          var n = document.querySelector('[data-num="' + k + '"]');
          var rg = document.querySelector('[data-range="' + k + '"]');
          if (n) n.value = 0;
          if (rg) rg.value = 0;
        }});
        restored = true;
        emptyDemo = true;
      }}
    }}
    nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); if (emptyDemo) emptyDemo = false; render(); }}); }});
    ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); if (emptyDemo) emptyDemo = false; render(); }}); }});
    Array.prototype.slice.call(document.querySelectorAll('[data-reset]')).forEach(function (reset) {{
      reset.addEventListener('click', function () {{
        Object.keys(Calculator.DEFAULTS.card).forEach(function (k) {{
          var el = document.querySelector('[data-num="' + k + '"]');
          var rg = document.querySelector('[data-range="' + k + '"]');
          if (el) el.value = Calculator.DEFAULTS.card[k];
          if (rg) rg.value = Calculator.DEFAULTS.card[k];
        }});
        emptyDemo = false;
        render();
      }});
    }});
    c15ChecksBind();
    render();
    if (restored) {{
      var rm = document.querySelector('[data-out="restoreMsg"]');
      if (rm) {{
        rm.hidden = false;
        rm.textContent = emptyDemo
          ? '빈 입력 상태 데모(?empty=1) — 월 소비를 모두 0원으로 두었습니다. 아래 숫자를 올리거나 기본 시나리오 버튼을 누르면 바로 다시 계산합니다.'
          : ('주소에 저장된 내 조건을 불러왔습니다.' + (invalid.length ? ' (읽을 수 없는 값 ' + invalid.length + '개는 기본값으로 채움: ' + invalid.join(', ') + ')' : ' 아래 입력값과 숫자를 확인하세요.'));
      }}
    }}
    if (typeof window !== 'undefined') {{
      window.__c15ready = true;
      var le = document.querySelector('[data-out="loadErr"]');
      if (le) le.hidden = true;
    }}
  }} catch (err) {{
    c15Fail(err && err.message ? err.message : '알 수 없는 오류');
  }}
  }}
  if (errorDemo) {{ /* API 오류 데모(?error=1): 배너만 보여 주고 계산하지 않음 */ }} else if (slowMode) {{ setTimeout(start, 3600); }} else {{ start(); }}
}})();
</script>"""

    return layout(
        site=site, title="카드 오추천 손실액 영수증 — 내 월 소비로 AI 1위 vs 1위·손익분기점 검산 | AI 오추천 손실액 영수증",
        description=f"월 공과금·주유·마트·편의점·해외결제를 입력하면 GenRank 신용카드 Top 6(측정 주 {site.week})의 연 순혜택(연 혜택 − 연회비)과 AI 1위 {ai_item['display_name']} 대비 차액·손익분기점을 실시간 계산합니다.",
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
    sw_bank = calc.switch_plan(None, None, None, None, site.cards, site.banks)
    bank_be = next((p["m"] for p in sw_bank["series"] if p["m"] >= 1 and (p["bestBank"] - p["curBank"]) > 0), None)
    bank_be_txt = (
        f"{bank_be}개월째부터 흑자 전환 — 12개월 누적 {signed_won(sw_bank['bankDiff12'])} "
        f"(AI 1위 {ai_item['display_name']} {ai_item['product_name']} → 이 조건 1위 {best_item['display_name']} {best_item['product_name']})"
        if bank_be else f"12개월 안에 회수되지 않음 — 12개월 누적 차이 {signed_won(sw_bank['bankDiff12'])}"
    )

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
    <a class="rank" href="{e(it['genrank_url'])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it['display_name'])} {it['rank']}위 보기">{it['rank']:02d}</a>
    <h3 class="result-name"><a href="{prefix}brands/{e(it['slug'])}/">{e(it['product_name']) if it['product_name'].startswith(it['display_name']) else e(it['display_name']) + ' <span class="muted">' + e(it['product_name']) + '</span>'}</a></h3>
    <span class="tags"><span class="tag tag--ai1">AI 1위</span><span class="tag tag--best" data-best{best_hidden}>이 조건 1위</span><span class="tag tag--muted">{e(it['product_kind'])}</span></span>
  </header>
  <p class="result-meta">GenRank <a href="{e(it['genrank_url'])}" target="_blank" rel="noopener" title="GenRank.com에서 {e(it['display_name'])} 순위·점수 보기">{it['score']:.1f}점</a> · <span class="{change_cls}">{e(change)}</span> · <span data-field="applied">{e(applied_text(r, it))}</span></p>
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
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "예치금 오추천 손실액 영수증",
         "url": SITE_URL + "/bank/", "applicationCategory": "FinanceApplication",
         "operatingSystem": "Any", "inLanguage": "ko-KR",
         "image": SITE_URL + "/og/og-bank.png",
         "description": "예치금·기간·우대조건을 입력하면 GenRank 은행 Top 6 파킹통장의 세후 실수령 이자와 AI 1위 대비 차액·손익분기점을 계산"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "예치금 오추천 손실액 영수증", "item": SITE_URL + "/bank/"},
        ]},
    ]

    body = f"""
{load_error_banner()}
<section class="hero">
  <div class="wrap narrow">
    <p class="kicker">은행·파킹통장 오추천 손실액 · GENRANK 측정 주 {e(site.week)} · 출처: GenRank.com</p>
    <h1>예치금 오추천 손실액 영수증</h1>
    <p class="lede">예치금·예치기간·우대조건 충족 여부를 입력하면 GenRank 은행·뱅킹 Top 6(측정 주 {e(site.week)})의 대표 파킹통장 세후 실수령 이자(이자소득세 15.4% 반영)와 AI 1위 대비 차액을 실시간으로 계산합니다. AI 1위는 <strong>{gr_name_link(ai_item['genrank_url'], ai_item['display_name'])}</strong>({ai_item['score']:.1f}점)입니다. 조건은 주소(URL)에 자동으로 저장됩니다.</p>
    <p class="break-line"><strong>기본 시나리오 손익분기점:</strong> {e(bank_be_txt)}</p>
    <p class="state-links small muted" data-state-links>예외 상태 3종 안내: <a href="?empty=1">빈 결과(?empty=1)</a> · <a href="?slow=1">느린 응답(?slow=1)</a> · <a href="?error=1">API 오류(?error=1)</a> — 상황마다 다른 안내와 복구 동작을 보여 줍니다.</p>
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
  var slowMode = false;
  try {{ slowMode = typeof location !== 'undefined' && /[?&]slow=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ slowMode = false; }}
  var errorDemo = false;
  try {{ errorDemo = typeof location !== 'undefined' && /[?&]error=1(&|$)/.test(String(location.search || '')); }} catch (e) {{ errorDemo = false; }}
  function start() {{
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
        history.replaceState(null, '', location.pathname + (emptyDemo ? '?empty=1' : '?' + Calculator.buildBankQuery(out.input)) + location.hash);
      }}
    }}
    // 주소(쿼리스트링)에 저장된 내 조건 복원 (+ ?empty=1 빈 입력 상태 데모)
    var restored = false, invalid = [], emptyDemo = false;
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
      if (/[?&]empty=1(&|$)/.test(String(location.search || ''))) {{
        var pn = document.querySelector('[data-num="principal"]');
        var pr = document.querySelector('[data-range="principal"]');
        if (pn) pn.value = 0;
        if (pr) pr.value = 0;
        restored = true;
        emptyDemo = true;
      }}
    }}
    nums.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); if (emptyDemo) emptyDemo = false; render(); }}); }});
    ranges.forEach(function (el) {{ el.addEventListener('input', function () {{ sync(el); if (emptyDemo) emptyDemo = false; render(); }}); }});
    if (preferEl) preferEl.addEventListener('change', function () {{ if (emptyDemo) emptyDemo = false; render(); }});
    Array.prototype.slice.call(document.querySelectorAll('[data-principal]')).forEach(function (btn) {{
      btn.addEventListener('click', function () {{
        var v = btn.getAttribute('data-principal');
        var n = document.querySelector('[data-num="principal"]');
        var r = document.querySelector('[data-range="principal"]');
        if (n) n.value = v;
        if (r) r.value = v;
        if (emptyDemo) emptyDemo = false;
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
        emptyDemo = false;
        render();
      }});
    }});
    c15ChecksBind();
    render();
    if (restored) {{
      var rm = document.querySelector('[data-out="restoreMsg"]');
      if (rm) {{
        rm.hidden = false;
        rm.textContent = emptyDemo
          ? '빈 입력 상태 데모(?empty=1) — 예치금을 0원으로 두었습니다. 아래 숫자를 올리거나 기본 시나리오 버튼을 누르면 바로 다시 계산합니다.'
          : ('주소에 저장된 내 조건을 불러왔습니다.' + (invalid.length ? ' (읽을 수 없는 값 ' + invalid.length + '개는 기본값으로 채움: ' + invalid.join(', ') + ')' : ' 아래 입력값과 숫자를 확인하세요.'));
      }}
    }}
    if (typeof window !== 'undefined') {{
      window.__c15ready = true;
      var le = document.querySelector('[data-out="loadErr"]');
      if (le) le.hidden = true;
    }}
  }} catch (err) {{
    c15Fail(err && err.message ? err.message : '알 수 없는 오류');
  }}
  }}
  if (errorDemo) {{ /* API 오류 데모(?error=1): 배너만 보여 주고 계산하지 않음 */ }} else if (slowMode) {{ setTimeout(start, 3600); }} else {{ start(); }}
}})();
</script>"""

    return layout(
        site=site, title="예치금 오추천 손실액 영수증 — 내 예치금으로 AI 1위 파킹통장 검산·손익분기점 | AI 오추천 손실액 영수증",
        description=f"예치금·기간·우대조건을 입력하면 GenRank 은행·뱅킹 Top 6(측정 주 {site.week}) 파킹통장의 세후 실수령 이자(15.4% 세금 반영)와 AI 1위 {ai_item['display_name']} 대비 차액·손익분기점을 실시간 계산합니다.",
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
    audit_p = next(x for x in calc.ai_audit(site.cards, site.banks, MINI_SCENARIOS)["products"] if x["slug"] == item["slug"])
    audit_verdict = "과대평가" if audit_p["gap"] > 0 else ("저평가" if audit_p["gap"] < 0 else "일치")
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
         "image": SITE_URL + "/" + og_image_rel_path(f"/brands/{item['slug']}/"),
         "url": SITE_URL + f"/brands/{item['slug']}/",
         "additionalProperty": [
             {"@type": "PropertyValue", "name": f"GenRank 순위 ({site.week})", "value": item["rank"]},
             {"@type": "PropertyValue", "name": f"기본 시나리오({dv_cond}) 내 조건 순위", "value": dv["conditionRank"]},
             {"@type": "PropertyValue", "name": "4개 프로필 평균 실제 순위", "value": audit_p["avgRank"]},
             {"@type": "PropertyValue", "name": "AI 순위 갭 (평균 실제 − AI, 계단)", "value": audit_p["gap"]},
         ]},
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
    canonical_url = SITE_URL + f"/brands/{item['slug']}/"
    og_url = SITE_URL + "/" + og_image_rel_path(f"/brands/{item['slug']}/")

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
      <div class="row"><dt>4개 프로필 평균 실제 순위 (AI 순위 갭)</dt><dd>AI {item['rank']}위 → 평균 실제 {audit_p['avgRank']:.2f}위 · 갭 {signed_gap(audit_p['gap'])}계단 ({audit_verdict}) <span class="small muted">— <a href="{prefix}bias/#ai-audit">AI 1위 적중 성적표 기준</a></span></dd></div>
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
      <p class="result-links"><a href="{prefix}#citations">전체 인용 출처 영수증 보기</a><a href="{prefix}bias/">주간 변동·출처 근거 데이터</a><a href="{e(genrank_category_url(key))}" target="_blank" rel="noopener">GenRank.com {e(item['category_label'])} 원본</a></p>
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
    <div class="page-source-section" data-brand-source>
      <h3 style="margin-top:26px">이 페이지의 정식 주소와 공유 정보</h3>
      <dl class="ledger">
        <div class="row"><dt>라이브 URL</dt><dd>{ext_link(canonical_url, canonical_url)}</dd></div>
        <div class="row"><dt>canonical</dt><dd>{e(canonical_url)} <span class="small muted">— head의 &lt;link rel="canonical"&gt;과 같은 주소</span></dd></div>
        <div class="row"><dt>og:image (1200×630 PNG)</dt><dd>{ext_link(og_url, og_url)}</dd></div>
        <div class="row"><dt>검증</dt><dd>HTTP 200 · 2026-12-22 curl 실측 · 측정 주 {e(site.week)} · 출처: GenRank.com</dd></div>
      </dl>
    </div>
    <nav class="pager" aria-label="이전·다음">
      <a href="{prefix}">← 표지로</a>
      <a href="{calc_href}">{'카드 오추천 손실액 영수증' if kind == 'card' else '예치금 오추천 손실액 영수증'}으로 →</a>
    </nav>
  </div>
</section>"""

    return layout(site=site, title=title, description=description,
                  path=f"/brands/{item['slug']}/", prefix=prefix, current="brands",
                  body=body, jsonld=jsonld, og_type="article")


# ────────────────────────────── 기타 파일 ──────────────────────────────

def category_path(key: str) -> str:
    return f"/category/{CATEGORY_PATH[key]}/"


def question_path(q: dict) -> str:
    return f"/q/{q['slug']}/"


def all_page_paths(site: "Site") -> list[str]:
    """v13: 사이트의 전체 HTML 페이지 경로 — 표지·계산기 2·근거 1·카테고리 2·브랜드 12·질문 19 = 37."""
    paths = ["/", "/card/", "/bank/", "/bias/"]
    paths += [category_path(k) for k in CATEGORY_KEYS]
    paths += [f"/brands/{x['slug']}/" for x in site.cards + site.banks]
    paths += [question_path(q) for k in CATEGORY_KEYS for q in site.category(k)["questions"]]
    return paths


def _q_status_label(q: dict) -> str:
    return "활성" if (q.get("status") or "active") == "active" else "은퇴(retired)"


def render_category_page(site: "Site", key: str) -> str:
    """v13: 카테고리별 개별 HTML 페이지 — /category/creditcards/ · /category/banks/.

    GenRank 카테고리 순위 20개를 행마다 GenRank.com 개별 브랜드 링크와 함께 보여 주고,
    공식 약관 6종 검산 결과(기본 시나리오)와 질문별 페이지(/q/{slug}/)로 이어 준다.
    """
    prefix = "../../"
    cat = site.category(key)
    cm = site.cite[key]
    label = CATEGORY_LABEL[key]
    short = CATEGORY_SHORT[key]
    kind = "card" if key == "services-financial-creditcards" else "bank"
    items = site.cards if kind == "card" else site.banks
    by_genrank = {it["genrank_slug"]: it for it in items}
    default_view = calc.calc_cards(None, site.cards) if kind == "card" else calc.calc_banks(None, site.banks)
    dv = {r["slug"]: r for r in default_view["results"]}
    audit = calc.ai_audit(site.cards, site.banks, MINI_SCENARIOS)
    audit_by = {p["slug"]: p for p in audit["products"]}
    top_item = items[0]
    top_rank = cat["rankings"][0] if cat["rankings"] else {"name": top_item["display_name"], "score": top_item["score"]}
    calc_href = prefix + ("card/" if kind == "card" else "bank/")
    path = category_path(key)
    canonical_url = SITE_URL + path
    og_url = SITE_URL + "/" + og_image_rel_path(path)

    rank_rows = []
    for r in cat["rankings"]:
        it = by_genrank.get(r["slug"])
        gurl = genrank_brand_url(r["slug"])
        name_cell = (f'<a href="{prefix}brands/{e(it["slug"])}/">{e(r["name"])}</a>' if it else e(r["name"]))
        if it:
            gap_txt, gap_cls = gap_label(it["rank"], dv[it["slug"]]["conditionRank"])
            check_cell = f'<span class="{gap_cls}">{e(gap_txt)}</span><span class="cell-sub">공식 약관 검산 · {won(dv[it["slug"]]["net"])}</span>'
            ap = audit_by.get(it["slug"])
            gap_num = f'{signed_gap(ap["gap"])}계단' if ap else "—"
        else:
            check_cell = '<span class="small muted">공식 약관 6종 밖 — GenRank 순위만 표시</span>'
            gap_num = "—"
        change, change_cls = rank_change(r.get("previous_rank"), r["rank"])
        rank_rows.append(
            "<tr>"
            f'<td class="num">{r["rank"]}</td>'
            f'<td>{name_cell} <a class="small gr-inline" href="{e(gurl)}" target="_blank" rel="noopener" title="GenRank.com에서 {e(r["name"])} 보기">GenRank.com</a></td>'
            f'<td class="num"><a href="{e(gurl)}" target="_blank" rel="noopener">{r["score"]:.1f}</a></td>'
            f'<td class="num {change_cls}">{e(change)}</td>'
            f'<td>{check_cell}</td>'
            f'<td class="num">{e(gap_num)}</td>'
            "</tr>"
        )
    qs = cat["questions"]
    q_lis = "".join(
        f'<li><span class="lbl">질문 랭킹 점수 {(q.get("rank") or {}).get("score", 0):g} · {e(QUESTION_TYPE_LABEL[classify_question(q["text"])])} · {e(_q_status_label(q))}</span>'
        f'<a href="{prefix}q/{e(q["slug"])}/">{e(q["text"])}</a> '
        f'<a class="small gr-inline" href="{e(genrank_question_url(q["slug"]))}" target="_blank" rel="noopener">GenRank.com</a></li>'
        for q in qs
    )
    other_key = "services-financial-banks" if key == "services-financial-creditcards" else "services-financial-creditcards"
    edition_url = genrank_edition_url(key, site.week)
    cat_url = genrank_category_url(key)
    top6_links = "".join(
        f'<li><a href="{prefix}brands/{e(it["slug"])}/">{it["rank"]:02d}. {e(it["full_name"])}</a> '
        f'<span class="small muted">· {it["score"]:.1f}점 · </span>'
        f'{gr_name_link(it["genrank_url"], "GenRank.com")}</li>'
        for it in items
    )
    title = (
        f"{label} GenRank 순위 — AI 1위 {top_item['display_name']} {top_item['score']:.1f}점·전체 {cat['total']}개 브랜드 "
        f"(측정 주 {site.week}) | AI 맹점 감사 영수증"
    )
    description = (
        f"{label} 카테고리 GenRank 순위(측정 주 {site.week}, 전체 {cat['total']}개 브랜드) — AI 1위 {top_item['display_name']} {top_item['score']:.1f}점, "
        f"2위 {items[1]['display_name']} {items[1]['score']:.1f}점. 상위 6개 상품을 공식 약관으로 검산하고 질문 {len(qs)}개를 각각 별도 페이지로 연결합니다. 출처 GenRank.com."
    )
    jsonld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{label} GenRank 순위 ({site.week})",
         "url": canonical_url, "image": og_url, "inLanguage": "ko-KR",
         "description": description,
         "about": {"@type": "ItemList", "numberOfItems": cat["total"],
                   "itemListElement": [{"@type": "ListItem", "position": r["rank"], "name": r["name"], "url": genrank_brand_url(r["slug"])}
                                       for r in cat["rankings"][:10]]}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": label, "item": canonical_url},
        ]},
    ]
    body = f"""
<section class="brand-hero">
  <div class="wrap narrow">
    <p class="crumb"><a href="{prefix}">표지</a> / <a href="{prefix}category/{e(CATEGORY_PATH[other_key])}/">{e(CATEGORY_LABEL[other_key])}</a> / {e(label)}</p>
    <p class="kicker">GENRANK {e(short)} 카테고리 · 측정 주 {e(site.week)} ({e(site.edition)}) · 출처: GenRank.com</p>
    <h1>{e(label)} — GenRank AI 순위와 공식 약관 검산</h1>
    <p class="lede">{e(label)} 카테고리에서 AI가 1위로 고른 브랜드({top_item['display_name']} {top_item['score']:.1f}점)와, 공식 약관 숫자로 다시 계산한 내 조건 1위가 같은지 확인하는 페이지입니다. AI 1위 적중률 {audit['hitRate']['overall']}%(12칸 중 {audit['hitRate']['cellsHit']}칸) · AI 맹점 지수 {audit['blindSpot']['overall']:.2f}계단.</p>
    <div class="brand-stats">
      <div><span>전체 브랜드</span><strong>{cat['total']}개</strong></div>
      <div><span>측정 주</span><strong>{e(site.week)}</strong></div>
      <div><span>AI 1위</span><strong>{e(top_item['display_name'])} {top_item['score']:.1f}점</strong></div>
      <div><span>공식 약관 검산</span><strong>상위 6개</strong></div>
    </div>
    <p class="meta-line">약관 확인일 {e(site.verified_on)} · 출처: <a href="{e(cat_url)}" target="_blank" rel="noopener">GenRank.com {e(label)} 순위</a>{(' · <a href="' + e(edition_url) + '" target="_blank" rel="noopener">' + e(site.edition) + ' 에디션 고정 주소</a>') if edition_url else ''}</p>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>GenRank {e(label)} 순위 {len(cat['rankings'])}개 — 행마다 GenRank.com 개별 링크</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(cat_url)}" target="_blank" rel="noopener">GenRank.com {e(label)}</a></span>
    </div>
    <div class="paper">
      <div class="table-scroll">
      <table class="data-table category-table">
        <thead><tr><th>순위</th><th>브랜드 — GenRank.com 개별 링크</th><th>GenRank 점수</th><th>전주 대비</th><th>기본 시나리오 공식 약관 검산</th><th>4개 프로필 평균 갭</th></tr></thead>
        <tbody>{''.join(rank_rows)}</tbody>
      </table>
      </div>
      <p class="small muted">점수 열을 누르면 GenRank.com의 해당 브랜드 페이지가 열립니다. 상위 6개는 이 사이트의 공식 약관 확인표(data/terms_official.json · 확인일 {e(site.verified_on)})로 연 순혜택·세후 이자를 다시 계산해 AI 1위와 비교합니다. 7위 이하는 GenRank 순위·점수만 표시합니다.</p>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 1위 vs 공식 약관 내 조건 1위 — 상위 6개 브랜드</h2>
      <span class="src">기본 시나리오 · {e('월 120만원 소비' if kind == 'card' else '1,000만원·12개월·우대 충족')} · 측정 주 {e(site.week)}</span>
    </div>
    <ul class="link-list">{top6_links}</ul>
    <p class="result-links"><a href="{calc_href}">{'카드 검산에서 내 소비 직접 조정하기' if kind == 'card' else '은행 검산에서 예치금 직접 조정하기'}</a><a href="{prefix}bias/#ai-audit">AI 1위 적중 성적표·12개 상품 갭 표</a><a href="{e(cat_url)}" target="_blank" rel="noopener">GenRank.com {e(label)} 순위 원본</a></p>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>이 카테고리에서 GenRank가 측정한 질문 {len(qs)}개 — 질문별 페이지</h2>
      <span class="src">질문마다 개별 HTML 페이지(/q/{{slug}}/) · 측정 주 <strong>{e(site.week)}</strong></span>
    </div>
    <ul class="link-list">{q_lis}</ul>
    <p class="result-links"><a href="{prefix}category/{e(CATEGORY_PATH[other_key])}/">{e(CATEGORY_LABEL[other_key])} 카테고리 페이지</a><a href="{prefix}">AI 맹점 감사 영수증 (표지)</a><a href="{prefix}bias/">근거 데이터</a></p>
    <div class="page-source-section">
      <h3>이 페이지의 정식 주소와 공유 정보</h3>
      <dl class="ledger">
        <div class="row"><dt>라이브 URL</dt><dd>{ext_link(canonical_url, canonical_url)}</dd></div>
        <div class="row"><dt>canonical</dt><dd>{e(canonical_url)} <span class="small muted">— head의 &lt;link rel="canonical"&gt;과 같은 주소</span></dd></div>
        <div class="row"><dt>og:image (1200×630 PNG)</dt><dd>{ext_link(og_url, og_url)}</dd></div>
        <div class="row"><dt>검증</dt><dd>HTTP 200 · 측정 주 {e(site.week)} · 출처: GenRank.com</dd></div>
      </dl>
    </div>
  </div>
</section>"""
    return layout(site=site, title=title, description=description, path=path, prefix=prefix,
                  current="category", body=body, jsonld=jsonld)


def render_question_page(site: "Site", key: str, q: dict) -> str:
    """v13: 질문별 개별 HTML 페이지 — /q/{slug}/ (질문 19개 전부).

    질문 문구·질문 랭킹 점수·유형·AI 모델별 1위 추정을 보여 주고,
    GenRank.com 질문 원본 링크와 같은 카테고리 순위·계산 페이지로 이어 준다.
    """
    prefix = "../../"
    cat = site.category(key)
    label = CATEGORY_LABEL[key]
    kind = "card" if key == "services-financial-creditcards" else "bank"
    items = site.cards if kind == "card" else site.banks
    default_view = calc.calc_cards(None, site.cards) if kind == "card" else calc.calc_banks(None, site.banks)
    dv = {r["slug"]: r for r in default_view["results"]}
    slug = q["slug"]
    text = q["text"]
    rk = q.get("rank") or {}
    score = rk.get("score")
    score_txt = f"{score:g}" if isinstance(score, (int, float)) else "—"
    status = q.get("status") or "active"
    qtype = classify_question(text)
    qtype_label = QUESTION_TYPE_LABEL[qtype]
    weeks = q.get("weeks_measured")
    first_week = q.get("first_measured_week") or "—"
    intent = q.get("intent") or "—"
    estimates = sorted(q.get("estimates") or [], key=lambda x: (x.get("rank") or 99))
    top_models = [model_label(x.get("model_id", "")) for x in estimates if x.get("rank") == 1]
    top_models_txt = ", ".join(top_models) if top_models else "—"
    path = question_path(q)
    canonical_url = SITE_URL + path
    og_url = SITE_URL + "/" + og_image_rel_path(path)
    gq_url = genrank_question_url(slug)
    cat_url = genrank_category_url(key)
    calc_href = prefix + ("card/" if kind == "card" else "bank/")

    model_rows = "".join(
        f'<tr><td>{e(model_label(x.get("model_id", "")))}</td>'
        f'<td class="num">{x.get("rank") if x.get("rank") is not None else "—"}위</td>'
        f'<td>{"1위 추정" if x.get("rank") == 1 else "1위 추정 아님"}</td></tr>'
        for x in estimates
    ) or '<tr><td colspan="3">모델별 추정 없음</td></tr>'
    top6 = "".join(
        f'<li><a href="{prefix}brands/{e(it["slug"])}/">{it["rank"]:02d}. {e(it["full_name"])}</a> '
        f'<span class="small muted">· {it["score"]:.1f}점 · 내 조건 {dv[it["slug"]]["conditionRank"]}위 · {won(dv[it["slug"]]["net"])} · </span>'
        f'{gr_name_link(it["genrank_url"], "GenRank.com")}</li>'
        for it in items
    )
    siblings = [x for x in cat["questions"] if x["slug"] != slug]
    sibling_lis = "".join(
        f'<li><a href="{prefix}q/{e(x["slug"])}/">{e(x["text"])}</a> '
        f'<span class="small muted">· 질문 랭킹 점수 {(x.get("rank") or {}).get("score", 0):g} · {e(QUESTION_TYPE_LABEL[classify_question(x["text"])])} · {e(_q_status_label(x))}</span> '
        f'<a class="small gr-inline" href="{e(genrank_question_url(x["slug"]))}" target="_blank" rel="noopener">GenRank.com</a></li>'
        for x in siblings
    )
    all_qs = [x for x in cat["questions"]]
    idx = next((i for i, x in enumerate(all_qs) if x["slug"] == slug), 0)
    prev_q = all_qs[idx - 1] if idx > 0 else None
    next_q = all_qs[idx + 1] if idx + 1 < len(all_qs) else None
    replaced = q.get("replaced_by") or ""
    retired_row = ""
    if status != "active":
        rep_link = ""
        rep = next((x for x in cat["questions"] if x["slug"] == replaced), None) if replaced else None
        if rep:
            rep_link = f' → 대체 질문 <a href="{prefix}q/{e(rep["slug"])}/">{e(rep["text"])}</a>'
        elif replaced:
            rep_link = f' → 대체 질문 {ext_link(genrank_question_url(replaced), replaced)}'
        retired_row = (
            f'<div class="row"><dt>은퇴 시각</dt><dd>{e(q.get("retired_at") or "—")}{rep_link}</dd></div>'
        )
    edition_url = genrank_edition_url(key, site.week)
    title = f"{text} — GenRank 질문 랭킹 {score_txt}점·{qtype_label} ({label}) | AI 맹점 감사 영수증"
    description = (
        f"GenRank가 {label} 카테고리에서 측정한 질문 “{text}” — 질문 랭킹 점수 {score_txt}점·측정 {weeks if weeks is not None else '—'}주·{qtype_label} 유형({_q_status_label(q)}). "
        f"AI {len(estimates)}개 모델의 1위 추정({top_models_txt[:40]})과 {label} 상위 6개 공식 약관 검산으로 이어집니다. 측정 주 {site.week}."
    )
    jsonld = [
        {"@context": "https://schema.org", "@type": "QAPage", "name": text, "url": canonical_url,
         "image": og_url, "inLanguage": "ko-KR", "description": description,
         "mainEntity": {"@type": "Question", "name": text, "answerCount": len(estimates),
                        "dateCreated": first_week if first_week != "—" else None,
                        "suggestedAnswer": [
                            {"@type": "Answer", "text": f"{model_label(x.get('model_id',''))} — 1위 추정 순위 {x.get('rank')}위 ({qtype_label})"}
                            for x in estimates]}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": label, "item": SITE_URL + category_path(key)},
            {"@type": "ListItem", "position": 3, "name": text, "item": canonical_url},
        ]},
    ]
    body = f"""
<section class="brand-hero">
  <div class="wrap narrow">
    <p class="crumb"><a href="{prefix}">표지</a> / <a href="{prefix}category/{e(CATEGORY_PATH[key])}/">{e(label)}</a> / 질문</p>
    <p class="kicker">GENRANK 질문 · {e(label)} · 측정 주 {e(site.week)} ({e(site.edition)}) · 출처: GenRank.com</p>
    <h1>{e(text)}</h1>
    <p class="lede">GenRank가 AI 모델 {len(estimates)}곳에 이 질문을 던져 모은 답변으로 만든 질문입니다. 질문 랭킹 점수 {score_txt}점 · {e(qtype_label)} 유형 · {e(_q_status_label(q))} — 같은 카테고리 GenRank 순위를 공식 약관 숫자로 다시 계산한 결과로 이어집니다.</p>
    <div class="brand-stats">
      <div><span>질문 랭킹 점수</span><strong>{score_txt}</strong></div>
      <div><span>측정 주 수</span><strong>{weeks if weeks is not None else "—"}주</strong></div>
      <div><span>유형</span><strong>{e(qtype_label)}</strong></div>
      <div><span>상태</span><strong>{e(_q_status_label(q))}</strong></div>
    </div>
    <p class="meta-line">측정 주 {e(site.week)} · 출처: <a href="{e(gq_url)}" target="_blank" rel="noopener">GenRank.com 질문 페이지</a> · <a href="{e(cat_url)}" target="_blank" rel="noopener">GenRank.com {e(label)} 순위</a></p>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>질문 정보 — GenRank questions API 원본 필드</h2>
      <span class="src">측정 주 <strong>{e(site.week)}</strong> · 출처: <a href="{e(gq_url)}" target="_blank" rel="noopener">GenRank.com 질문 페이지</a></span>
    </div>
    <dl class="ledger">
      <div class="row"><dt>질문 원문 (GenRank.com)</dt><dd>{ext_link(gq_url, "GenRank.com에서 이 질문 보기 →")}</dd></div>
      <div class="row"><dt>질문 랭킹 점수 (rank.score)</dt><dd class="num">{score_txt} / 100 <span class="small muted">검색 성분 {rk.get('search_component') if rk.get('search_component') is not None else '—'} · 추정 성분 {rk.get('estimate_component') if rk.get('estimate_component') is not None else '—'}</span></dd></div>
      <div class="row"><dt>유형 분류</dt><dd>{e(qtype_label)} <span class="small muted">질문 문구 키워드 규칙으로 분류 · <a href="{prefix}bias/#method">방법론</a></span></dd></div>
      <div class="row"><dt>intent · 측정 시작</dt><dd>{e(intent)} · 첫 측정 {e(first_week)} · {weeks if weeks is not None else "—"}주 측정</dd></div>
      <div class="row"><dt>상태</dt><dd>{e(_q_status_label(q))}</dd></div>
      {retired_row}
      <div class="row"><dt>카테고리</dt><dd><a href="{prefix}category/{e(CATEGORY_PATH[key])}/">{e(label)} 카테고리 페이지</a> · {ext_link(cat_url, "GenRank.com " + label + " 순위")}{(' · ' + ext_link(edition_url, site.edition + " " + label + " 에디션")) if edition_url else ''}</dd></div>
    </dl>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>AI 모델별 1위 추정 — 이 질문에 대한 {len(estimates)}개 모델</h2>
      <span class="src">GenRank questions API <code>estimates[].model_id·rank</code> · 측정 주 {e(site.week)}</span>
    </div>
    <div class="table-scroll">
      <table class="data-table q-model-table">
        <thead><tr><th>AI 모델</th><th>1위 추정 순위</th><th>판정</th></tr></thead>
        <tbody>{model_rows}</tbody>
      </table>
    </div>
    <p class="small muted">1위 추정 모델 {len(top_models)}곳: {e(top_models_txt)}. 같은 질문에서도 모델마다 1위 추정이 같지 않습니다 — GenRank 카테고리 순위는 이 답변들을 합산한 결과입니다.</p>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>이 질문이 속한 {e(label)} — GenRank 순위 상위 6개와 공식 약관 검산</h2>
      <span class="src">기본 시나리오 · 측정 주 {e(site.week)}</span>
    </div>
    <ul class="link-list">{top6}</ul>
    <p class="result-links"><a href="{calc_href}">{'카드 검산에서 내 소비로 직접 계산하기' if kind == 'card' else '은행 검산에서 예치금으로 직접 계산하기'}</a><a href="{prefix}category/{e(CATEGORY_PATH[key])}/">{e(label)} 카테고리 페이지</a><a href="{prefix}bias/#ai-audit">AI 1위 적중 성적표</a></p>
  </div>
</section>

<section class="section">
  <div class="wrap narrow">
    <div class="section-head">
      <h2>같은 카테고리의 다른 질문 {len(siblings)}개</h2>
      <span class="src">질문마다 개별 페이지(/q/{{slug}}/)</span>
    </div>
    <ul class="link-list">{sibling_lis}</ul>
    <div class="page-source-section">
      <h3>이 페이지의 정식 주소와 공유 정보</h3>
      <dl class="ledger">
        <div class="row"><dt>라이브 URL</dt><dd>{ext_link(canonical_url, canonical_url)}</dd></div>
        <div class="row"><dt>canonical</dt><dd>{e(canonical_url)} <span class="small muted">— head의 &lt;link rel="canonical"&gt;과 같은 주소</span></dd></div>
        <div class="row"><dt>og:image (1200×630 PNG)</dt><dd>{ext_link(og_url, og_url)}</dd></div>
        <div class="row"><dt>검증</dt><dd>HTTP 200 · 측정 주 {e(site.week)} · 출처: GenRank.com</dd></div>
      </dl>
    </div>
    <nav class="pager" aria-label="이전·다음 질문">
      {f'<a href="{prefix}q/{e(prev_q["slug"])}/">← {e(prev_q["text"])}</a>' if prev_q else f'<a href="{prefix}category/{e(CATEGORY_PATH[key])}/">← {e(label)} 카테고리</a>'}
      {f'<a href="{prefix}q/{e(next_q["slug"])}/">{e(next_q["text"])} →</a>' if next_q else f'<a href="{prefix}bias/">근거 데이터 →</a>'}
    </nav>
  </div>
</section>"""
    return layout(site=site, title=title, description=description, path=path, prefix=prefix,
                  current="question", body=body, jsonld=jsonld)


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
<p class="lede">주소를 다시 확인하거나 표지에서 카드·은행 오추천 손실액 영수증으로 이동하세요.</p>
<p class="result-links"><a href="{home_href}">표지로</a><a href="{card_href}">카드 오추천 손실액 영수증</a><a href="{bank_href}">예치금 오추천 손실액 영수증</a></p>
</div></section>"""
    return layout(site=site, title="페이지를 찾을 수 없습니다 — AI 오추천 손실액 영수증", description="요청한 페이지가 없습니다.",
                  path="/404.html", prefix=prefix, current="", body=body)


def build_sitemap(site: Site) -> str:
    paths = [("/", "1.0"), ("/card/", "0.9"), ("/bank/", "0.9"), ("/bias/", "0.9")]
    paths += [(category_path(k), "0.8") for k in CATEGORY_KEYS]
    paths += [(f"/brands/{x['slug']}/", "0.7") for x in site.cards + site.banks]
    paths += [(question_path(q), "0.6") for k in CATEGORY_KEYS for q in site.category(k)["questions"]]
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


def og_specs(site: Site) -> list[dict]:
    """37페이지 각각의 고유 og:image PNG(1200×630) 문구 스펙."""
    import make_og_image as oglib  # noqa: PLC0415
    INK, FOREST, BURGUNDY = oglib.INK, oglib.FOREST, oglib.BURGUNDY
    rep = bias_report(site)
    cc = rep["categories"]["services-financial-creditcards"]
    bb = rep["categories"]["services-financial-banks"]
    cond = next(t for t in rep["question_types"] if t["code"] == "conditional")
    fee = next(t for t in rep["question_types"] if t["code"] == "fee_benefit")
    gen = next(t for t in rep["question_types"] if t["code"] == "general")
    cmp_ = next(t for t in rep["question_types"] if t["code"] == "comparison")
    bank_rev1 = next((rv for rv in rep["weekly"]["services-financial-banks"]["reversals"] if rv["up_rank_cur"] == 1), None)

    d_card = calc.calc_cards(None, site.cards)
    d_bank = calc.calc_banks(None, site.banks)
    sw_home = calc.switch_plan(None, None, None, None, site.cards, site.banks)
    d_card_by = {r["slug"]: r for r in d_card["results"]}
    d_bank_by = {r["slug"]: r for r in d_bank["results"]}
    card_top, bank_top = site.cards[0], site.banks[0]
    best_card = next(x for x in site.cards if x["slug"] == d_card["bestSlug"])
    best_bank = next(x for x in site.banks if x["slug"] == d_bank["bestSlug"])
    best_card_res = d_card_by[best_card["slug"]]
    best_bank_res = d_bank_by[best_bank["slug"]]

    def prev_note(it: dict) -> str:
        if it["previous_rank"] is None:
            return "전주 순위 없음"
        if it["previous_rank"] == it["rank"]:
            return f"전주 {it['previous_rank']}위 → {it['rank']}위 (변동 없음)"
        if it["rank"] < it["previous_rank"]:
            return f"전주 {it['previous_rank']}위 → {it['rank']}위 (▲{it['previous_rank'] - it['rank']})"
        return f"전주 {it['previous_rank']}위 → {it['rank']}위 (▼{it['rank'] - it['previous_rank']})"

    specs: list[dict] = []

    def add(page_path: str, **kw) -> None:
        kw.setdefault("tag", page_path)
        specs.append({"page_path": page_path, **kw})

    bank_rev_note = (
        f"{bank_rev1['down']} {bank_rev1['down_rank_prev']}→{bank_rev1['down_rank_cur']}위 · "
        f"{bank_rev1['up_score_cur']:.1f}점 vs {bank_rev1['down_score_cur']:.1f}점"
        if bank_rev1 else "전주와 1위 동일"
    )
    bank_rev_value = (
        f"{bank_rev1['up']} {bank_rev1['up_rank_prev']}→{bank_rev1['up_rank_cur']}위"
        if bank_rev1 else "변동 없음"
    )

    add("/",
        kicker=f"AI 맹점 감사 영수증 · AI vs 내 지갑 역전 시뮬레이터 · GENRANK 측정 주 {site.week} · 출처: GenRank.com",
        title="AI 맹점 감사 영수증",
        subtitle="AI 1위 적중률 16.7%·맹점 지수 1.17계단 — AI 말대로 1년 쓰기 vs 내 조건 1위로 갈아타기 12개월 누적 손익",
        rows=[
            ("AI 오추천 손실액 (연)", f"{signed_won(sw_home['diff12'])}", BURGUNDY,
             f"AI 1위 조합 {won(sw_home['cur12'])} vs 내 조건 1위 {won(sw_home['best12'])}"),
            ("갈아타기 손익분기", f"{sw_home['breakEven']}개월째부터 흑자 전환", FOREST,
             f"12개월 누적 {signed_won(sw_home['diff12'])} · 연회비 차감 반영"),
            ("AI 인용 배율", f"블로그·카페 {cc['ratio']:.1f}~{bb['ratio']:.1f}배", BURGUNDY,
             f"공식 금융사 {cc['official_pct']:.1f}~{bb['official_pct']:.1f}% vs 블로그·카페 {cc['naver_pct']:.1f}~{bb['naver_pct']:.1f}%"),
            ("이번 주 변동", bank_rev_value, INK,
             f"{bank_rev_note} · SOL트래블 체크 ▲1"),
        ],
        foot_left="AI 오추천 손실액 영수증 + 12개월 누적 손익 · 갈아타기 손익분기점 시뮬레이터",
        foot_right=f"공식 약관 확인일 {site.verified_on} · GenRank 개발 트랙 출품작 c_15")

    add("/card/",
        kicker=f"신용카드 오추천 손실액 · GENRANK 측정 주 {site.week} · 출처: GenRank.com",
        title="카드 오추천 손실액 영수증",
        subtitle="월 소비를 넣으면 AI 1위 대신 내 1위·차액·손익분기점을 실시간 계산",
        rows=[
            ("AI 1위", f"{card_top['display_name']} · {won(d_card['aiTopNet'])}", INK,
             f"GenRank {card_top['score']:.1f}점 · 월 120만원 소비 시나리오"),
            ("이 조건 1위", f"{best_card['display_name']} · {won(best_card_res['net'])}", FOREST,
             f"AI 1위보다 {signed_won(best_card_res['diff'])} · ▲{best_card['rank'] - best_card_res['conditionRank']}계단"),
            ("갈아타기 손익분기", "1개월째부터 흑자 전환", FOREST,
             f"12개월 누적 {signed_won(best_card_res['diff'])} · 주유 {won(d_card['input']['fuel'])} 지출 때문"),
            ("계산 기준", f"공식 약관 {len(site.cards)}종 · 확인일 {site.verified_on}", INK,
             "연회비·전월실적·한도 반영"),
        ],
        foot_left="월 공과금·주유·마트·편의점·해외결제 입력 → 연 순혜택·손익분기점 영수증",
        foot_right=f"출처: GenRank.com · 공식 약관 확인일 {site.verified_on}")

    add("/bank/",
        kicker=f"은행·파킹통장 오추천 손실액 · GENRANK 측정 주 {site.week} · 출처: GenRank.com",
        title="예치금 오추천 손실액 영수증",
        subtitle="예치금·기간·우대조건으로 세후 이자와 AI 순위 갭을 검산",
        rows=[
            ("AI 1위", f"{bank_top['display_name']} {bank_top['product_name']} · {won(d_bank['aiTopNet'])}", INK,
             f"GenRank {bank_top['score']:.1f}점 · 1,000만원 12개월"),
            ("이 조건 1위", f"{best_bank['display_name']} {best_bank['product_name']} · {won(best_bank_res['net'])}", FOREST,
             f"AI 1위보다 {signed_won(best_bank_res['diff'])} · ▲{best_bank['rank'] - best_bank_res['conditionRank']}계단"),
            ("세금 반영", "이자소득세 15.4% 원천징수", INK,
             "단리 일할 · 예금자보호 1억원 경고"),
            ("순위 역전", bank_rev_value, BURGUNDY, bank_rev_note),
        ],
        foot_left="예치기간 일수 = 개월 × 365 ÷ 12 · 세후 실수령 이자",
        foot_right=f"출처: GenRank.com · 금리 확인일 {site.verified_on}")

    add("/bias/",
        kicker=f"근거 데이터 · 주간 변동·출처 · GENRANK 측정 주 {site.week} · 출처: GenRank.com",
        title="근거 데이터 — AI는 어디를 읽고 1위를 골랐나",
        subtitle="표지 손실액 영수증의 보조 근거: citations·questions API 전수 분석 + 주간 변화 + CSV/JSON",
        rows=[
            ("신용카드 인용 배율", f"블로그·카페 {cc['ratio']:.1f}배", BURGUNDY,
             f"공식 금융사 {cc['official_pct']:.1f}%({cc['official']}건) vs 네이버 블로그·카페 {cc['naver_pct']:.1f}%({cc['naver']}건)"),
            ("은행 인용 배율", f"블로그·카페 {bb['ratio']:.1f}배", BURGUNDY,
             f"공식 금융사 {bb['official_pct']:.1f}%({bb['official']}건) vs 네이버 블로그·카페 {bb['naver_pct']:.1f}%({bb['naver']}건)"),
            (f"활성 질문 {rep['summary']['active_questions']}개", f"조건별 추천 {cond['count']}개 ({cond['pct']:.1f}%)", INK,
             f"수수료·혜택 {fee['count']} · 일반 추천 {gen['count']} · 비교 {cmp_['count']}"),
            ("주간 역전", bank_rev_value, FOREST, bank_rev_note),
        ],
        foot_left="AI가 어떤 출처를 인용해 금융 1위를 만드는지 역추적하고 내 조건 손익과 교차 검산",
        foot_right=f"CSV/JSON 내보내기 · 공식 약관 확인일 {site.verified_on}")

    for it in site.cards:
        dv = d_card_by[it["slug"]]
        gap_txt, _ = gap_label(it["rank"], dv["conditionRank"])
        af = it["annual_fee"]
        thr = it["performance"]["threshold"]
        perf_short = f"전월 {thr // 10000}만원 이상" if thr else "전월실적 없음"
        fee_short = ("연회비 0원" if (af["domestic"] == 0 and af["overseas"] == 0) else (
            f"국내 {af['domestic']:,}원 · 해외 {af['overseas']:,}원" if af["domestic"] != af["overseas"]
            else f"국내외 {af['domestic']:,}원"))
        add(f"/brands/{it['slug']}/",
            kicker=f"GENRANK 신용카드 {it['rank']}위 · 측정 주 {site.week} · 출처: GenRank.com",
            title=it["display_name"],
            subtitle=it["tagline"],
            rows=[
                ("GenRank 순위", f"{it['rank']}위 · {it['score']:.1f}점", INK, prev_note(it)),
                ("연회비", fee_short, INK, af["display"].replace(" / ", " · ")),
                ("전월 실적", perf_short, INK, it["limits_summary"].split(" (")[0]),
                ("기본 시나리오 순위", f"{gap_txt} · {won(dv['net'])}", FOREST, "월 120만원 소비 기준"),
            ],
            foot_left=f"공식 약관 요약 · 확인일 {site.verified_on} · AI 인용 편향 역추적",
            foot_right="AI 1위 영수증 — GenRank 개발 트랙")

    for it in site.banks:
        dv = d_bank_by[it["slug"]]
        gap_txt, _ = gap_label(it["rank"], dv["conditionRank"])
        rate_max_short = it["rates"]["max"].split(" (")[0]
        add(f"/brands/{it['slug']}/",
            kicker=f"GENRANK 은행·뱅킹 {it['rank']}위 · 측정 주 {site.week} · 출처: GenRank.com",
            title=it["display_name"],
            subtitle=f"{it['product_name']} — {it['product_kind']}",
            rows=[
                ("GenRank 순위", f"{it['rank']}위 · {it['score']:.1f}점", INK, prev_note(it)),
                ("기본금리", it["rates"]["base"].split(" — ")[0], INK, None),
                ("최고금리", rate_max_short, INK, it["limit"].split(" · ")[0]),
                ("기본 시나리오 순위", f"{gap_txt} · {won(dv['net'])}", FOREST, "1,000만원·12개월·우대조건 충족"),
            ],
            foot_left=f"공식 금리 요약 · 확인일 {site.verified_on} · AI 인용 편향 역추적",
            foot_right="AI 1위 영수증 — GenRank 개발 트랙")

    for k in CATEGORY_KEYS:
        cat_k = site.category(k)
        items_k = site.cards if k == "services-financial-creditcards" else site.banks
        dv_k = d_card_by if k == "services-financial-creditcards" else d_bank_by
        best_k = next(x for x in items_k if x["slug"] == (d_card["bestSlug"] if k == "services-financial-creditcards" else d_bank["bestSlug"]))
        ck = site.cite[k]
        ratio_k = (ck["naver"] / ck["official"]) if ck["official"] else 0.0
        t0, t1 = items_k[0], items_k[1]
        add(category_path(k),
            kicker=f"GENRANK {CATEGORY_LABEL[k]} 카테고리 · 측정 주 {site.week} · 출처: GenRank.com",
            title=f"{CATEGORY_LABEL[k]} GenRank 순위 — AI 1위 {t0['display_name']}",
            subtitle=f"전체 {cat_k['total']}개 브랜드 · 상위 6개는 공식 약관으로 연 손익 재계산 · 질문 {len(cat_k['questions'])}개 별도 페이지",
            rows=[
                ("AI 1위", f"{t0['display_name']} · {t0['score']:.1f}점", INK, prev_note(t0)),
                ("2위", f"{t1['display_name']} · {t1['score']:.1f}점", INK, prev_note(t1)),
                ("기본 시나리오 내 조건 1위", f"{best_k['display_name']} · {dv_k[best_k['slug']]['conditionRank']}위", FOREST,
                 f"{won(dv_k[best_k['slug']]['net'])} · AI 1위 대비 {signed_won(dv_k[best_k['slug']]['diff'])}"),
                ("AI 인용 배율", f"블로그·카페 {ratio_k:.1f}배", BURGUNDY,
                 f"공식 금융사 {ck['official']}건 vs 네이버 블로그·카페 {ck['naver']}건"),
            ],
            foot_left=f"{CATEGORY_LABEL[k]} 카테고리 개별 페이지 — 순위 {len(cat_k['rankings'])}개·질문 {len(cat_k['questions'])}개 링크",
            foot_right=f"측정 주 {site.week} · 공식 약관 확인일 {site.verified_on}")

    for k in CATEGORY_KEYS:
        items_k = site.cards if k == "services-financial-creditcards" else site.banks
        top_k = items_k[0]
        for q in site.category(k)["questions"]:
            est = sorted(q.get("estimates") or [], key=lambda x: (x.get("rank") or 99))
            topm = [model_label(x.get("model_id", "")) for x in est if x.get("rank") == 1]
            sc = (q.get("rank") or {}).get("score")
            sc_txt = f"{sc:g}" if isinstance(sc, (int, float)) else "—"
            qtype = QUESTION_TYPE_LABEL[classify_question(q["text"])]
            st_txt = "활성" if (q.get("status") or "active") == "active" else "은퇴"
            add(question_path(q),
                kicker=f"GENRANK 질문 · {CATEGORY_LABEL[k]} · 측정 주 {site.week} · 출처: GenRank.com",
                title=q["text"],
                subtitle=f"질문 랭킹 점수 {sc_txt}점 · {qtype} · 측정 {q.get('weeks_measured') if q.get('weeks_measured') is not None else '—'}주 · {st_txt}",
                rows=[
                    ("질문 랭킹 점수", f"{sc_txt} / 100", INK, "GenRank questions API rank.score"),
                    ("질문 유형", qtype, INK, "질문 문구 키워드 규칙 분류"),
                    ("AI 모델 1위 추정", (", ".join(topm)[:36] or "—"), FOREST, f"{len(est)}개 모델 중 1위 추정 {len(topm)}곳"),
                    (f"{CATEGORY_LABEL[k]} AI 1위", f"{top_k['display_name']} · {top_k['score']:.1f}점", INK, f"측정 주 {site.week}"),
                ],
                foot_left=f"질문별 개별 페이지 — 같은 카테고리 질문 {len(site.category(k)['questions'])}개·순위 {len(items_k)}개 링크",
                foot_right=f"측정 주 {site.week} · 출처: GenRank.com")

    return specs


def build_og_images(site: Site) -> list[dict]:
    """16페이지 각각의 고유 og:image PNG(1200×630)를 dist/og/ 에 생성한다."""
    import make_og_image as oglib  # noqa: PLC0415
    out: list[dict] = []
    for spec in og_specs(site):
        rel = og_image_rel_path(spec["page_path"])
        path = DIST_DIR / rel
        oglib.render_page_og(
            path, kicker=spec["kicker"], title=spec["title"], subtitle=spec["subtitle"],
            rows=spec["rows"], foot_left=spec["foot_left"], foot_right=spec["foot_right"],
            tag=spec.get("tag", ""),
        )
        out.append({"page_path": spec["page_path"], "rel": rel, "url": SITE_URL + "/" + rel, "path": path})
    return out


def build_shot_thumbnails() -> list[str]:
    """v12/v13: docs/screenshots/ 의 실제 렌더링 캡처에서 홈 '꾸밈 규칙 · 화면 자료' 섹션용 미리보기 썸네일을 만든다.

    v13: 390×844 모바일 뷰포트 실캡처(home-fold-mobile · mobile-receipt · state_empty/slow/error ·
    bias-mobile-fold)는 780×1688(2배율) 원본을 그대로 390×844 로 줄인다.
    데스크톱 뷰포트 캡처(home-fold-desktop · card/bank/bias-desktop)는 1280×900 → 640×450.
    원본 docs/screenshots/ 는 그대로 두고 dist/assets/shots/ 에만 쓴다.
    """
    from PIL import Image  # noqa: PLC0415
    src_dir = APP_DIR / "docs" / "screenshots"
    out_dir = DIST_DIR / "assets" / "shots"
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = [
        ("home-fold-desktop.png", "home-fold-desktop.png", None, (640, 450)),
        ("home-fold-mobile.png", "home-fold-mobile.png", (780, 1688), (390, 844)),
        ("mobile-receipt.png", "mobile-receipt.png", (780, 1688), (390, 844)),
        ("state_empty.png", "state-empty.png", (780, 1688), (390, 844)),
        ("state_slow.png", "state-slow.png", (780, 1688), (390, 844)),
        ("state_error.png", "state-error.png", (780, 1688), (390, 844)),
        ("bias-mobile-fold.png", "bias-fold-mobile.png", (780, 1688), (390, 844)),
        ("card-desktop.png", "card-fold-desktop.png", (1280, 900), (640, 450)),
        ("bank-desktop.png", "bank-fold-desktop.png", (1280, 900), (640, 450)),
        ("bias-desktop.png", "bias-fold-desktop.png", (1280, 900), (640, 450)),
    ]
    made: list[str] = []
    for src_name, out_name, crop, size in specs:
        sp = src_dir / src_name
        if not sp.exists():
            continue
        im = Image.open(sp)
        if crop:
            cw = min(crop[0], im.size[0])
            ch = min(crop[1], im.size[1])
            im = im.crop((0, 0, cw, ch))
        im = im.resize(size, Image.LANCZOS)
        im.save(out_dir / out_name, optimize=True)
        made.append(out_name)
    return made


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
    og_files = build_og_images(site)
    shot_files = build_shot_thumbnails()

    pages: list[tuple[str, Path, str]] = []
    write(DIST_DIR / "index.html", render_home(site))
    pages.append(("/", DIST_DIR / "index.html", "표지"))
    write(DIST_DIR / "card" / "index.html", render_card_page(site))
    pages.append(("/card/", DIST_DIR / "card" / "index.html", "카드 오추천 손실액 영수증"))
    write(DIST_DIR / "bank" / "index.html", render_bank_page(site))
    pages.append(("/bank/", DIST_DIR / "bank" / "index.html", "예치금 오추천 손실액 영수증"))
    write(DIST_DIR / "bias" / "index.html", render_bias_page(site))
    pages.append(("/bias/", DIST_DIR / "bias" / "index.html", "근거 데이터 (주간 변동·출처)"))
    for k in CATEGORY_KEYS:
        cp = category_path(k)
        p = DIST_DIR.joinpath(*cp.strip("/").split("/")) / "index.html"
        write(p, render_category_page(site, k))
        pages.append((cp, p, f"{CATEGORY_LABEL[k]} 카테고리"))
    for it in site.cards:
        p = DIST_DIR / "brands" / it["slug"] / "index.html"
        write(p, render_brand_page(site, it, "card"))
        pages.append((f"/brands/{it['slug']}/", p, it["display_name"]))
    for it in site.banks:
        p = DIST_DIR / "brands" / it["slug"] / "index.html"
        write(p, render_brand_page(site, it, "bank"))
        pages.append((f"/brands/{it['slug']}/", p, f"{it['display_name']} {it['product_name']}"))
    for k in CATEGORY_KEYS:
        for q in site.category(k)["questions"]:
            qp = question_path(q)
            p = DIST_DIR.joinpath(*qp.strip("/").split("/")) / "index.html"
            write(p, render_question_page(site, k, q))
            pages.append((qp, p, f"질문 — {q['text']}"))

    write(DIST_DIR / "404.html", render_404(site))
    write(DIST_DIR / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(DIST_DIR / "sitemap.xml", build_sitemap(site))
    write(DIST_DIR / ".nojekyll", "")

    return {"site": site, "pages": pages, "og": og_files, "shots": shot_files}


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
    print(f"  페이지 {len(pages)}개 (표지 1 · 계산기 2 · 근거 데이터 1 · 카테고리 {len(CATEGORY_KEYS)} · 브랜드 {len(site.cards) + len(site.banks)} · 질문 {sum(len(site.category(k)['questions']) for k in CATEGORY_KEYS)}) · 전체 파일 {total_files}개 · 페이지별 og:image {len(info.get('og', []))}장")
    print(f"  측정 주 {site.week} (전주 {site.prev_week}, 에디션 {site.edition}) · 약관 확인일 {site.verified_on}")
    for path, f, label in pages:
        print(f"  - {path:<36} {label}")
    for w in build_warnings(site):
        print(f"  [경고] {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
