#!/usr/bin/env python3
"""카드·은행 손익 계산 (Python) — static/calculator.js 와 동일한 규칙.

build.py가 기본 시나리오 요약을 서버 렌더링할 때 사용하고,
tests/parity.js 가 브라우저 JS 계산과 이 Python 계산을 비교한다.
"""
from __future__ import annotations

import math

TAX_RATE = 0.154
EPS = 1e-7

DEFAULTS = {
    "card": {
        "total": 1200000,
        "utility": 150000,
        "fuel": 300000,
        "mart": 250000,
        "convenience": 100000,
        "overseas": 150000,
        "mileValue": 10,
        "fuelPrice": 1700,
    },
    "bank": {"principal": 10000000, "months": 12, "prefer": True},
}


def floor_won(x: float) -> int:
    return math.floor(x + EPS)


def _num(v, fallback):
    try:
        if v is None:
            return fallback
        s = str(v).strip().replace(",", "")
        return float(s)
    except (TypeError, ValueError):
        return fallback


def normalize_card_input(src: dict | None) -> dict:
    d = DEFAULTS["card"]
    src = src or {}
    total = max(0.0, _num(src.get("total"), d["total"]))
    utility = max(0.0, _num(src.get("utility"), d["utility"]))
    fuel = max(0.0, _num(src.get("fuel"), d["fuel"]))
    mart = max(0.0, _num(src.get("mart"), d["mart"]))
    convenience = max(0.0, _num(src.get("convenience"), d["convenience"]))
    overseas = max(0.0, _num(src.get("overseas"), d["overseas"]))
    mile_value = max(1.0, _num(src.get("mileValue"), d["mileValue"]))
    fuel_price = max(500.0, _num(src.get("fuelPrice"), d["fuelPrice"]))
    sum_cats = utility + fuel + mart + convenience + overseas
    effective_total = max(total, sum_cats)
    other = max(0.0, effective_total - sum_cats)
    return {
        "total": total,
        "utility": utility,
        "fuel": fuel,
        "mart": mart,
        "convenience": convenience,
        "overseas": overseas,
        "mileValue": mile_value,
        "fuelPrice": fuel_price,
        "sumCats": sum_cats,
        "effectiveTotal": effective_total,
        "other": other,
        "totalAdjusted": total < sum_cats,
    }


def _calc_mr_life(s: dict, p: dict) -> dict:
    lines = []
    t = s["effectiveTotal"]
    if t < p["threshold"]:
        return {"qualified": False, "monthly": 0,
                "lines": [{"label": "전월 이용금액 30만원 미만 — 할인 없음", "amount": 0}]}
    bucket = None
    for b in p["buckets"]:
        if t >= b["min"] and (b["max"] is None or t < b["max"]):
            bucket = b
            break
    if bucket is None:
        bucket = p["buckets"][-1]

    util = min(s["utility"] * p["util_rate"], p["util_tx_cap"], bucket["util_cap"])
    conv = min(s["convenience"] * p["conv_rate"], p["conv_month_cap"], bucket["time_cap"])
    mart = min(s["mart"] * p["mart_rate"], p["mart_tx_cap"])
    fuel_base = min(s["fuel"], p["fuel_month_base"])
    fuel = fuel_base * (p["fuel_per_liter"] / s["fuelPrice"])
    weekend = min(mart + fuel, bucket["weekend_cap"])

    util, conv, weekend = floor_won(util), floor_won(conv), floor_won(weekend)
    if util > 0:
        lines.append({"label": "공과금 10% 할인 (월 1회·1회 5만원 상한)", "amount": util})
    if conv > 0:
        lines.append({"label": "TIME 할인 10% — 편의점", "amount": conv})
    if weekend > 0:
        lines.append({"label": "주말 할인 — 마트 10%·주유 리터당 60원", "amount": weekend})
    if not lines:
        lines.append({"label": "할인 대상 지출 없음", "amount": 0})
    if bucket["max"] is None:
        bmax = f"{bucket['min'] / 10000:g}만원 이상"
        seg = bmax
    else:
        seg = f"{bucket['min'] / 10000:g}만~{bucket['max'] / 10000:g}만 미만"
    lines.append({"label": f"적용 구간: {seg}", "amount": None})
    return {"qualified": True, "monthly": util + conv + weekend, "lines": lines}


def _calc_deep_oil(s: dict, p: dict) -> dict:
    lines = []
    perf = max(0.0, s["effectiveTotal"] - s["fuel"]) if p.get("exclude_fuel_from_perf") else s["effectiveTotal"]
    if perf < p["threshold"]:
        return {"qualified": False, "monthly": 0,
                "lines": [{"label": "전월 이용금액 30만원 미만 — 할인 없음 (주유비는 실적 제외)", "amount": 0}]}
    limit = p["limit_high"] if perf >= p["limit_high_from"] else p["limit_low"]
    fuel = floor_won(min(s["fuel"], limit) * p["fuel_rate"])
    life = floor_won(min(s["convenience"], limit) * p["life_rate"])
    if fuel > 0:
        lines.append({"label": f"주유 10% — 선택 정유사 1곳 (월 이용금액 한도 {limit / 10000:g}만원)", "amount": fuel})
    if life > 0:
        lines.append({"label": f"생활 5% — 편의점 (월 이용금액 한도 {limit / 10000:g}만원)", "amount": life})
    if not lines:
        lines.append({"label": "할인 대상 지출 없음", "amount": 0})
    lines.append({"label": f"적용 구간: 실적 {perf / 10000:.0f}만원 (주유 제외)", "amount": None})
    return {"qualified": True, "monthly": fuel + life, "lines": lines}


def _calc_samsung(s: dict, p: dict) -> dict:
    lines = []
    eligible = max(0.0, s["effectiveTotal"] - (s["utility"] if p.get("utility_excluded") else 0.0))
    base_miles = math.floor(eligible / 1000)
    dom_extra = math.floor((s["fuel"] + s["convenience"]) / 1000)
    ovs_extra = math.floor(s["overseas"] / 1000)
    pick_overseas = ovs_extra > dom_extra
    extra_raw = ovs_extra if pick_overseas else dom_extra
    extra = min(extra_raw, p["extra_month_cap"])
    total_miles = base_miles + extra
    benefit = floor_won(total_miles * s["mileValue"])
    lines.append({"label": f"기본 적립 {base_miles:,}마일 × {s['mileValue']:g}원",
                  "amount": floor_won(base_miles * s["mileValue"])})
    if extra > 0:
        opt = "해외형" if pick_overseas else "국내형 — 주유·편의점"
        lines.append({"label": f"특별 적립 {extra:,}마일 ({opt}, 월 2,000마일 한도)",
                      "amount": floor_won(extra * s["mileValue"])})
    lines.append({"label": f"적립 대상 금액: 월 {eligible:,.0f}원 (공과금 제외)", "amount": None})
    return {"qualified": True, "monthly": benefit, "lines": lines}


def _calc_hana(s: dict, p: dict) -> dict:
    lines = []
    eligible = max(0.0, s["effectiveTotal"] - (s["utility"] if p.get("utility_excluded") else 0.0))
    domestic = max(0.0, eligible - s["overseas"])
    dom_reward = floor_won(domestic * p["domestic_rate"])
    credit_overseas = min(s["overseas"] * p["overseas_rate"], p["overseas_month_cap"]) - s["overseas"] * p["fx_fee_rate"]
    fx_waiver = s["overseas"] * p["fx_fee_rate"]
    use_credit = credit_overseas >= fx_waiver
    overseas_benefit = floor_won(max(0.0, credit_overseas if use_credit else fx_waiver))
    if dom_reward > 0:
        lines.append({"label": "국내 가맹점 1.0% 하나머니 적립", "amount": dom_reward})
    if overseas_benefit > 0:
        label = ("해외 3% 적립 − 해외 이용수수료 1.2% (신용결제 설정 · 통합 월 5만 하나머니 한도)" if use_credit
                 else "외화 하나머니 결제 — 해외 이용수수료 1.2% 면제 (적립 없음)")
        lines.append({"label": label, "amount": overseas_benefit})
    if not lines:
        lines.append({"label": "적립 대상 지출 없음", "amount": 0})
    lines.append({"label": f"적립 대상 금액: 월 {eligible:,.0f}원 (공과금 제외)", "amount": None})
    return {"qualified": True, "monthly": dom_reward + overseas_benefit, "lines": lines}


def _calc_hyundai(s: dict, p: dict) -> dict:
    eligible = max(0.0, s["effectiveTotal"] - (s["utility"] if p.get("utility_excluded") else 0.0))
    benefit = floor_won(eligible * p["rate"])
    return {
        "qualified": True,
        "monthly": benefit,
        "lines": [
            {"label": "국내외 가맹점 0.8% 청구 할인", "amount": benefit},
            {"label": f"할인 대상 금액: 월 {eligible:,.0f}원 (공과금 제외 · 한도 없음)", "amount": None},
        ],
    }


def _calc_sol_check(s: dict, p: dict) -> dict:
    lines = []
    domestic_perf = max(0.0, s["effectiveTotal"] - s["utility"] - s["overseas"])
    qualified = domestic_perf >= p["domestic_threshold"]
    conv = floor_won(min(s["convenience"] * p["conv_rate"], p["conv_month_cap"])) if qualified else 0
    fx = floor_won(s["overseas"] * p["fx_fee_saved"])
    if fx > 0:
        lines.append({"label": "해외 결제 수수료 1.2% 면제 (상시 · 실적 무관)", "amount": fx})
    if conv > 0:
        lines.append({"label": "국내 편의점 5% (상시 · 전월 국내 30만원 이상 · 월 3,000원 한도)", "amount": conv})
    if not qualified and fx == 0:
        lines.append({"label": "적용되는 혜택 없음", "amount": 0})
    lines.append({
        "label": f"전월 국내 이용금액: {domestic_perf:,.0f}원 — " + ("30만원 충족" if qualified else "30만원 미만 (국내 혜택 없음)"),
        "amount": None,
    })
    return {"qualified": qualified, "monthly": conv + fx, "lines": lines}


CARD_CALC = {
    "shinhan-mr-life": _calc_mr_life,
    "shinhan-deep-oil": _calc_deep_oil,
    "samsung-mileage-platinum": _calc_samsung,
    "hana-travlog": _calc_hana,
    "hyundai-zero-edition3": _calc_hyundai,
    "shinhan-sol-travel-check": _calc_sol_check,
}


def apply_gaps(results: list[dict]) -> None:
    """AI 순위(rank) vs 내 조건 실제 순위(conditionRank) 갭.

    gap = rank - conditionRank → 양수면 AI보다 내 조건에서 상승(▲), 음수면 하락(▼).
    동점이면 AI 순위가 높은 쪽을 앞에 둔다(calculator.js 와 동일).
    """
    order = sorted(results, key=lambda r: (-r["net"], r["rank"]))
    for i, r in enumerate(order):
        r["conditionRank"] = i + 1
        r["gap"] = r["rank"] - (i + 1)


def calc_cards(inp: dict | None, cards: list[dict]) -> dict:
    """cards: [{slug, rank, calc_params, ...}] (terms_official.json 카드 항목)"""
    s = normalize_card_input(inp)
    results = []
    for card in cards:
        p = card["calc_params"]
        r = CARD_CALC[card["slug"]](s, p)
        annual_fee = _num(p.get("annual_fee"), 0)
        annual_benefit = r["monthly"] * 12
        results.append({
            "slug": card["slug"],
            "rank": card["rank"],
            "annualFee": int(annual_fee),
            "monthly": r["monthly"],
            "annualBenefit": annual_benefit,
            "net": annual_benefit - int(annual_fee),
            "qualified": r["qualified"],
            "lines": r["lines"],
            "diff": 0,
        })
    ai_top = next((r for r in results if r["rank"] == 1), None)
    best = max(results, key=lambda r: r["net"]) if results else None
    if ai_top:
        for r in results:
            r["diff"] = r["net"] - ai_top["net"]
    results.sort(key=lambda r: r["rank"])
    apply_gaps(results)
    return {
        "input": s,
        "results": results,
        "aiTopSlug": ai_top["slug"] if ai_top else None,
        "aiTopNet": ai_top["net"] if ai_top else 0,
        "bestSlug": best["slug"] if best else None,
        "bestNet": best["net"] if best else 0,
    }


def tier_interest(principal: float, tiers: list, days: int) -> int:
    remaining = principal
    interest = 0
    for cap, rate in tiers:
        if remaining <= 0:
            break
        portion = remaining if cap is None else min(remaining, cap)
        interest += floor_won(portion * (rate / 100.0) * days / 365.0)
        remaining -= portion
    return interest


def normalize_bank_input(src: dict | None) -> dict:
    d = DEFAULTS["bank"]
    src = src or {}
    principal = max(0.0, _num(src.get("principal"), d["principal"]))
    # JS Math.round 와 같은 반올림(0.5는 올림)을 사용한다.
    months = min(120, max(1, math.floor(_num(src.get("months"), d["months"]) + 0.5)))
    prefer = d["prefer"] if src.get("prefer") is None else bool(src.get("prefer"))
    return {"principal": principal, "months": months, "prefer": prefer,
            "days": math.floor(months * 365 / 12 + 0.5)}


def calc_banks(inp: dict | None, banks: list[dict]) -> dict:
    s = normalize_bank_input(inp)
    results = []
    for b in banks:
        spec = b["calc_spec"]
        tiers = spec["best_tiers"] if (s["prefer"] and spec["bonus_affects_calc"]) else spec["base_tiers"]
        pre_tax = tier_interest(s["principal"], tiers, s["days"])
        tax = floor_won(pre_tax * TAX_RATE)
        net = pre_tax - tax
        eff_rate = (pre_tax / s["principal"]) * (365 / s["days"]) * 100 if s["principal"] > 0 else 0.0
        results.append({
            "slug": b["slug"],
            "rank": b["rank"],
            "tiers": tiers,
            "preTax": pre_tax,
            "tax": tax,
            "net": net,
            "effRate": eff_rate,
            "bonusApplied": bool(s["prefer"] and spec["bonus_affects_calc"]),
            "diff": 0,
        })
    ai_top = next((r for r in results if r["rank"] == 1), None)
    best = max(results, key=lambda r: r["net"]) if results else None
    if ai_top:
        for r in results:
            r["diff"] = r["net"] - ai_top["net"]
    results.sort(key=lambda r: r["rank"])
    apply_gaps(results)
    return {
        "input": s,
        "results": results,
        "aiTopSlug": ai_top["slug"] if ai_top else None,
        "aiTopNet": ai_top["net"] if ai_top else 0,
        "bestSlug": best["slug"] if best else None,
        "bestNet": best["net"] if best else 0,
    }


def _item_name(it: dict, kind: str) -> str:
    """상품 표시 이름 — 카드 display_name / 은행 '은행명 상품명'(full_name)."""
    if it.get("full_name"):
        return it["full_name"]
    if kind == "bank":
        dn = it.get("display_name") or it.get("name") or it["slug"]
        pn = it.get("product_name") or ""
        return pn if pn.startswith(dn) else f"{dn} {pn}".strip()
    return it.get("display_name") or it.get("name") or it["slug"]


def ai_audit(cards: list[dict], banks: list[dict], scenarios: list[dict]) -> dict:
    """AI 1위 적중률 4종 매트릭스 & AI 맹점 지수 — 4개 생활 프로필 실측.

    각 프로필에 대해 카드·파킹통장·통합 지갑의 AI 1위와 공식 약관으로 계산한 실제 1위를
    calc_cards/calc_banks 결과 그대로 비교한다(추측·가공 없음).

    - hit: AI 1위 slug == 이 조건 실제 1위 slug.
    - products[].gap = avgRank - aiRank (계단).
        gap > 0 → AI 순위가 평균 실제 순위보다 높다 = AI 과대평가.
        gap < 0 → AI 순위가 평균 실제 순위보다 낮다 = AI 저평가.
    - blindSpot.overall = 12개 상품 |gap| 평균 (0 = 완전 일치, 5 = 최대).
    - hitRate.overall = 4개 프로필 × 3칸(카드·파킹통장·통합 지갑) = 12칸 중 일치 칸 비율.
    """
    card_by = {c["slug"]: c for c in cards}
    bank_by = {b["slug"]: b for b in banks}
    cond_ranks: dict[str, list[int]] = {c["slug"]: [] for c in cards}
    cond_ranks.update({b["slug"]: [] for b in banks})
    profiles = []
    hits = {"card": 0, "bank": 0, "wallet": 0}
    for sc in scenarios:
        c = calc_cards(sc["card"], cards)
        b = calc_banks(sc["bank"], banks)
        cby = {r["slug"]: r for r in c["results"]}
        bby = {r["slug"]: r for r in b["results"]}
        for r in c["results"]:
            cond_ranks[r["slug"]].append(r["conditionRank"])
        for r in b["results"]:
            cond_ranks[r["slug"]].append(r["conditionRank"])
        ai_c, best_c = cby[c["aiTopSlug"]], cby[c["bestSlug"]]
        ai_b, best_b = bby[b["aiTopSlug"]], bby[b["bestSlug"]]
        card_hit = ai_c["slug"] == best_c["slug"]
        bank_hit = ai_b["slug"] == best_b["slug"]
        wallet_hit = card_hit and bank_hit
        hits["card"] += int(card_hit)
        hits["bank"] += int(bank_hit)
        hits["wallet"] += int(wallet_hit)
        ai_total = c["aiTopNet"] + b["aiTopNet"]
        best_total = c["bestNet"] + b["bestNet"]
        profiles.append({
            "id": sc["id"], "label": sc["label"], "detail": sc.get("detail", ""),
            "aiCardSlug": ai_c["slug"], "aiCardName": _item_name(card_by[ai_c["slug"]], "card"),
            "aiCardNet": c["aiTopNet"],
            "bestCardSlug": best_c["slug"], "bestCardName": _item_name(card_by[best_c["slug"]], "card"),
            "bestCardNet": c["bestNet"],
            "cardDiff": best_c["net"] - ai_c["net"], "cardHit": card_hit,
            "aiBankSlug": ai_b["slug"], "aiBankName": _item_name(bank_by[ai_b["slug"]], "bank"),
            "aiBankNet": b["aiTopNet"],
            "bestBankSlug": best_b["slug"], "bestBankName": _item_name(bank_by[best_b["slug"]], "bank"),
            "bestBankNet": b["bestNet"],
            "bankDiff": best_b["net"] - ai_b["net"], "bankHit": bank_hit,
            "aiTotal": ai_total, "bestTotal": best_total, "totalDiff": best_total - ai_total,
            "walletHit": wallet_hit,
        })

    products = []
    for kind, items in (("card", cards), ("bank", banks)):
        for it in items:
            ranks = cond_ranks[it["slug"]]
            avg = (sum(ranks) / len(ranks)) if ranks else float(it["rank"])
            gap = avg - it["rank"]
            products.append({
                "kind": kind, "slug": it["slug"], "name": _item_name(it, kind),
                "aiRank": it["rank"], "condRanks": ranks,
                "avgRank": round(avg, 2), "gap": round(gap, 2), "absGap": round(abs(gap), 2),
                "bestCount": sum(1 for x in ranks if x == 1),
            })
    # 과대평가 TOP 1: gap 최대(동률이면 AI 순위가 더 높은 쪽), 숨은 1위 TOP 1: gap 최소(동률이면 실제 1위 횟수 많은 쪽)
    overrated = max(products, key=lambda p: (p["gap"], -p["aiRank"], p["slug"])) if products else None
    underrated = min(products, key=lambda p: (p["gap"], -p["bestCount"], p["aiRank"], p["slug"])) if products else None

    n = len(profiles)
    losses = [p["totalDiff"] for p in profiles]
    card_abs = [p["absGap"] for p in products if p["kind"] == "card"]
    bank_abs = [p["absGap"] for p in products if p["kind"] == "bank"]
    blind_overall = round(sum(p["absGap"] for p in products) / len(products), 2) if products else 0.0
    blind_card = round(sum(card_abs) / len(card_abs), 2) if card_abs else 0.0
    blind_bank = round(sum(bank_abs) / len(bank_abs), 2) if bank_abs else 0.0
    cells_total = n * 3
    cells_hit = hits["card"] + hits["bank"] + hits["wallet"]
    return {
        "n": n,
        "profiles": profiles,
        "hits": hits,
        "hitRate": {
            "card": round(hits["card"] / n * 100, 1) if n else 0.0,
            "bank": round(hits["bank"] / n * 100, 1) if n else 0.0,
            "wallet": round(hits["wallet"] / n * 100, 1) if n else 0.0,
            "overall": round(cells_hit / cells_total * 100, 1) if cells_total else 0.0,
            "cellsHit": cells_hit, "cellsTotal": cells_total,
        },
        "loss": {
            "total": sum(losses),
            "avg": round(sum(losses) / n, 2) if n else 0.0,
            "max": max(losses) if losses else 0,
            "min": min(losses) if losses else 0,
        },
        "products": products,
        "overrated": overrated,
        "underrated": underrated,
        "blindSpot": {"overall": blind_overall, "card": blind_card, "bank": blind_bank},
    }


def switch_plan(card_input: dict | None, bank_input: dict | None,
                cur_card_slug: str | None, cur_bank_slug: str | None,
                cards: list[dict], banks: list[dict], months: int = 12) -> dict:
    """갈아타기 손익분기점 시뮬레이션 (calculator.js 의 calcSwitch 와 동일 규칙).

    - 지금 쓰는 카드·통장(기본: AI 1위)을 그대로 1년 쓰는 경우와,
      이 조건 1위 카드·통장으로 갈아타는 경우의 월별 누적 순이익을 계산한다.
    - 카드 누적 순이익(m개월) = 월 혜택 × m − 연회비(가입 시점 차감).
      m=0 이면 −연회비.
    - 파킹통장 누적 순이익(m개월) = 예치기간 m개월의 세후 실수령 이자(단리 일할).
    - diff(m) = 갈아탄 쪽 누적 − 지금 그대로 누적. 1..months 중 처음 diff>0 인 m 이 손익분기점.
    """
    months = max(1, int(months))
    c = calc_cards(card_input, cards)
    b = calc_banks(bank_input, banks)
    cby = {r["slug"]: r for r in c["results"]}
    ai_card_slug = c["aiTopSlug"]
    cur_card_slug = cur_card_slug if cur_card_slug in cby else ai_card_slug
    cur_card = cby[cur_card_slug]
    best_card = cby[c["bestSlug"]]
    bby = {r["slug"]: r for r in b["results"]}
    ai_bank_slug = b["aiTopSlug"]
    cur_bank_slug = cur_bank_slug if cur_bank_slug in bby else ai_bank_slug
    best_bank_slug = b["bestSlug"]
    base_bank_input = b["input"]
    term = base_bank_input["months"]

    series = [{
        "m": 0,
        "curCard": -cur_card["annualFee"],
        "bestCard": -best_card["annualFee"],
        "curBank": 0,
        "bestBank": 0,
        "cur": -cur_card["annualFee"],
        "best": -best_card["annualFee"],
        "diff": cur_card["annualFee"] - best_card["annualFee"],
    }]
    for m in range(1, months + 1):
        # 예치기간(term)이 지나면 만기 이자 그대로 유지한다(재예치·금리 변동 없음 가정).
        m_bank = min(m, term)
        bm = {r["slug"]: r for r in calc_banks({"principal": base_bank_input["principal"], "months": m_bank,
                                                "prefer": base_bank_input["prefer"]}, banks)["results"]}
        cur_card_cum = cur_card["monthly"] * m - cur_card["annualFee"]
        best_card_cum = best_card["monthly"] * m - best_card["annualFee"]
        cur_bank_net = bm[cur_bank_slug]["net"]
        best_bank_net = bm[best_bank_slug]["net"]
        cur_total = cur_card_cum + cur_bank_net
        best_total = best_card_cum + best_bank_net
        series.append({
            "m": m,
            "curCard": cur_card_cum,
            "bestCard": best_card_cum,
            "curBank": cur_bank_net,
            "bestBank": best_bank_net,
            "cur": cur_total,
            "best": best_total,
            "diff": best_total - cur_total,
        })
    break_even = next((p["m"] for p in series if p["m"] >= 1 and p["diff"] > 0), None)
    last = series[-1]
    return {
        "months": months,
        "bankTerm": term,
        "curCardSlug": cur_card_slug,
        "bestCardSlug": best_card["slug"],
        "curBankSlug": cur_bank_slug,
        "bestBankSlug": best_bank_slug,
        "aiCardSlug": ai_card_slug,
        "aiBankSlug": ai_bank_slug,
        "curCardMonthly": cur_card["monthly"],
        "curCardFee": cur_card["annualFee"],
        "bestCardMonthly": best_card["monthly"],
        "bestCardFee": best_card["annualFee"],
        "curCardAnnual": cur_card["net"],
        "bestCardAnnual": best_card["net"],
        "curBankAnnual": last["curBank"],
        "bestBankAnnual": last["bestBank"],
        "series": series,
        "breakEven": break_even,
        "diff12": last["diff"],
        "cur12": last["cur"],
        "best12": last["best"],
        "cardDiff12": best_card["net"] - cur_card["net"],
        "bankDiff12": last["bestBank"] - last["curBank"],
        "sameCard": cur_card_slug == best_card["slug"],
        "sameBank": cur_bank_slug == best_bank_slug,
    }
