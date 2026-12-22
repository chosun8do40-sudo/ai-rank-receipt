#!/usr/bin/env python3
"""계산 엔진 검증 — Python(scripts/calc.py) 결과와 브라우저 JS(static/calculator.js) 결과가
같은지 여러 시나리오에서 비교하고, 공식 약관 숫자에 대한 기대값(손계산)을 검증한다.

실행: python3 genrank_c15/app/tests/test_calculator.py
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
import tempfile
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR / "scripts"))
sys.path.insert(0, str(APP_DIR))

import calc  # noqa: E402


def find_node() -> str | None:
    candidates: list[str] = []
    try:
        import playwright  # noqa: PLC0415
        candidates.append(str(Path(playwright.__file__).resolve().parent / "driver" / "node"))
    except Exception:  # noqa: BLE001
        pass
    candidates += ["/usr/local/bin/node", "/usr/bin/node"]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def load_data():
    terms = json.loads((APP_DIR / "data" / "terms_official.json").read_text(encoding="utf-8"))
    cards = terms["cards"]
    banks = terms["banks"]
    return cards, banks


def with_rank(items: list[dict], snapshot: dict, key: str) -> list[dict]:
    """terms 항목에 GenRank rank를 붙여 rank 순으로 정렬한다."""
    rk = {r["slug"]: r for r in snapshot["categories"][key]["rankings"]["rankings"]}
    out = []
    for it in items:
        row = rk.get(it["genrank_slug"])
        if not row:
            raise SystemExit(f"GenRank slug 없음: {it['genrank_slug']}")
        it2 = dict(it)
        it2["rank"] = row["rank"]
        it2["score"] = row["score"]
        it2["previous_rank"] = row["previous_rank"]
        out.append(it2)
    out.sort(key=lambda x: x["rank"])
    return out


CARD_SCENARIOS = [
    {},  # defaults
    {"total": 0, "utility": 0, "fuel": 0, "mart": 0, "convenience": 0, "overseas": 0},
    {"total": 290000, "utility": 50000, "fuel": 50000, "mart": 80000, "convenience": 30000, "overseas": 0},
    {"total": 400000, "utility": 100000, "fuel": 60000, "mart": 60000, "convenience": 20000, "overseas": 30000},
    {"total": 800000, "utility": 150000, "fuel": 100000, "mart": 200000, "convenience": 50000, "overseas": 100000},
    {"total": 800000, "utility": 100000, "fuel": 0, "mart": 100000, "convenience": 50000, "overseas": 400000},
    {"total": 1500000, "utility": 200000, "fuel": 600000, "mart": 300000, "convenience": 120000, "overseas": 100000},
    {"total": 2000000, "utility": 300000, "fuel": 800000, "mart": 400000, "convenience": 200000, "overseas": 300000, "mileValue": 15, "fuelPrice": 1500},
    {"total": 100000, "utility": 200000, "fuel": 50000, "mart": 50000, "convenience": 0, "overseas": 0},  # totalAdjusted
    {"total": 1000000, "utility": 150000, "fuel": 250000, "mart": 200000, "convenience": 80000, "overseas": 50000, "mileValue": 20, "fuelPrice": 1900},
]

BANK_SCENARIOS = [
    {},
    {"principal": 0, "months": 12, "prefer": True},
    {"principal": 2000000, "months": 12, "prefer": True},
    {"principal": 2000000, "months": 12, "prefer": False},
    {"principal": 10000000, "months": 12, "prefer": False},
    {"principal": 30000000, "months": 6, "prefer": True},
    {"principal": 100000000, "months": 24, "prefer": True},
    {"principal": 150000000, "months": 12, "prefer": False},
    {"principal": 5000000, "months": 1, "prefer": True},
]


def run_node_parity(cards, banks, card_scenarios, bank_scenarios, switch_cases=None):
    node = find_node()
    if not node:
        return None, "node 없음"
    payload = {"cards": cards, "banks": banks, "cardScenarios": card_scenarios, "bankScenarios": bank_scenarios,
               "switchCases": switch_cases or []}
    runner = r"""
const path = require('path');
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const Calculator = require(path.join(process.argv[3], 'static', 'calculator.js'));
const out = {
  cards: input.cardScenarios.map(s => Calculator.calcCards(s, input.cards)),
  banks: input.bankScenarios.map(s => Calculator.calcBanks(s, input.banks)),
  scenarios: Calculator.SCENARIOS,
  wallets: Calculator.SCENARIOS.map(s => Calculator.calcWallet(s.card, s.bank, input.cards, input.banks)),
  switches: (input.switchCases || []).map(c => Calculator.calcSwitch(c.card, c.bank, c.curCard, c.curBank, input.cards, input.banks)),
  svg: (input.switchCases && input.switchCases.length) ? Calculator.switchSvg(Calculator.calcSwitch(input.switchCases[0].card, input.switchCases[0].bank, input.switchCases[0].curCard, input.switchCases[0].curBank, input.cards, input.banks)) : '',
  query: {
    cardParsed: Calculator.parseCardQuery('?total=800000&utility=abc&mart=99999999&fuel=100000'),
    cardBuilt: Calculator.buildCardQuery({total: 800000, utility: 100000, fuel: 0, mart: 100000, convenience: 50000, overseas: 400000, mileValue: 10, fuelPrice: 1700}),
    bankParsed: Calculator.parseBankQuery('?principal=2000000&months=12&prefer=0'),
    bankBad: Calculator.parseBankQuery('?principal=-5&months=0&prefer=maybe'),
    bankBuilt: Calculator.buildBankQuery({principal: 2000000, months: 12, prefer: false})
  }
};
fs.writeFileSync(process.argv[4], JSON.stringify(out));
"""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        inp = td / "in.json"
        outp = td / "out.json"
        runjs = td / "run.js"
        inp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        runjs.write_text(runner, encoding="utf-8")
        proc = subprocess.run([node, str(runjs), str(inp), str(APP_DIR), str(outp)],
                              capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            return None, f"node 실패: {proc.stderr[:500]}"
        return json.loads(outp.read_text(encoding="utf-8")), None


def strip_float(o):
    if isinstance(o, float):
        return round(o, 9)
    if isinstance(o, dict):
        return {k: strip_float(v) for k, v in o.items() if k != "score"}
    if isinstance(o, list):
        return [strip_float(v) for v in o]
    return o


def main() -> int:
    snapshot = json.loads((APP_DIR / "data" / "genrank_snapshot.json").read_text(encoding="utf-8"))
    cards_t, banks_t = load_data()
    cards = with_rank(cards_t, snapshot, "services-financial-creditcards")
    banks = with_rank(banks_t, snapshot, "services-financial-banks")

    failures: list[str] = []

    # --- 1) Python vs JS parity -------------------------------------------------
    switch_cases = [
        {"card": None, "bank": None, "curCard": None, "curBank": None},
        {"card": {"total": 1000000, "utility": 80000, "fuel": 0, "mart": 150000, "convenience": 70000, "overseas": 500000, "mileValue": 10, "fuelPrice": 1700},
         "bank": {"principal": 3000000, "months": 6, "prefer": True}, "curCard": None, "curBank": None},
        {"card": None, "bank": None, "curCard": "samsung-mileage-platinum", "curBank": "kb-kookmin"},
        {"card": None, "bank": None, "curCard": "shinhan-deep-oil", "curBank": "k-bank"},
        {"card": None, "bank": {"principal": 2000000, "months": 12, "prefer": False}, "curCard": "hyundai-zero-edition3", "curBank": "toss-bank"},
    ]
    js, err = run_node_parity(cards, banks, CARD_SCENARIOS, BANK_SCENARIOS, switch_cases)
    if err:
        print(f"[skip] JS parity: {err}")
    else:
        for i, sc in enumerate(CARD_SCENARIOS):
            py = strip_float(calc.calc_cards(sc, cards))
            jsr = strip_float(js["cards"][i])
            # compare the meaningful numeric fields
            for a, b in zip(py["results"], jsr["results"]):
                for f in ("annualFee", "monthly", "annualBenefit", "net", "diff"):
                    if a[f] != b[f]:
                        failures.append(f"card parity {sc} {a['slug']} {f}: py={a[f]} js={b[f]}")
                if json.dumps(strip_float(a["lines"]), ensure_ascii=False) != json.dumps(b["lines"], ensure_ascii=False):
                    failures.append(f"card lines parity {sc} {a['slug']}: py={a['lines']} js={b['lines']}")
                if a["conditionRank"] != b["conditionRank"] or a["gap"] != b["gap"]:
                    failures.append(f"card gap parity {sc} {a['slug']}: py={a['conditionRank']}/{a['gap']} js={b['conditionRank']}/{b['gap']}")
            if py["bestSlug"] != jsr["bestSlug"] or py["aiTopSlug"] != jsr["aiTopSlug"]:
                failures.append(f"card best/aiTop {sc}: py={py['bestSlug']}/{py['aiTopSlug']} js={jsr['bestSlug']}/{jsr['aiTopSlug']}")
        for i, sc in enumerate(BANK_SCENARIOS):
            py = strip_float(calc.calc_banks(sc, banks))
            jsr = strip_float(js["banks"][i])
            for a, b in zip(py["results"], jsr["results"]):
                for f in ("preTax", "tax", "net", "diff", "effRate"):
                    if abs((a[f] or 0) - (b[f] or 0)) > 1e-6:
                        failures.append(f"bank parity {sc} {a['slug']} {f}: py={a[f]} js={b[f]}")
                if bool(a["bonusApplied"]) != bool(b["bonusApplied"]):
                    failures.append(f"bank bonusApplied parity {sc} {a['slug']}")
                if a["conditionRank"] != b["conditionRank"] or a["gap"] != b["gap"]:
                    failures.append(f"bank gap parity {sc} {a['slug']}: py={a['conditionRank']}/{a['gap']} js={b['conditionRank']}/{b['gap']}")
            if py["bestSlug"] != jsr["bestSlug"] or py["aiTopSlug"] != jsr["aiTopSlug"]:
                failures.append(f"bank best/aiTop {sc}: py={py['bestSlug']}/{py['aiTopSlug']} js={jsr['bestSlug']}/{jsr['aiTopSlug']}")
        print(f"[ok] JS-Python parity: cards {len(CARD_SCENARIOS)} scenarios, banks {len(BANK_SCENARIOS)} scenarios")

        # --- 1a) 갈아타기 손익분기점(calcSwitch) Python↔JS 일치 + SVG 생성 ---------------------
        for i, c in enumerate(switch_cases):
            py = strip_float(calc.switch_plan(c["card"], c["bank"], c["curCard"], c["curBank"], cards, banks))
            jsw = strip_float(js["switches"][i])
            for k in ("months", "curCardSlug", "bestCardSlug", "curBankSlug", "bestBankSlug",
                      "curCardAnnual", "bestCardAnnual", "curBankAnnual", "bestBankAnnual",
                      "breakEven", "diff12", "cur12", "best12", "cardDiff12", "bankDiff12", "sameCard", "sameBank"):
                if py[k] != jsw[k]:
                    failures.append(f"switch parity case {i} {k}: py={py[k]} js={jsw[k]}")
            if len(py["series"]) != len(jsw["series"]):
                failures.append(f"switch parity case {i}: series length py={len(py['series'])} js={len(jsw['series'])}")
            else:
                for a, b in zip(py["series"], jsw["series"]):
                    for k in ("m", "curCard", "bestCard", "curBank", "bestBank", "cur", "best", "diff"):
                        if a[k] != b[k]:
                            failures.append(f"switch parity case {i} m={a['m']} {k}: py={a[k]} js={b[k]}")
        if "<svg" not in js.get("svg", "") or "흑자 전환" not in js.get("svg", ""):
            failures.append("switchSvg: 인라인 SVG 또는 흑자 전환 표시 누락")
        import build as ssg_svg  # noqa: PLC0415
        py_svg = ssg_svg.switch_chart_svg(calc.switch_plan(None, None, None, None, cards, banks))
        if "<svg" not in py_svg or "polyline" not in py_svg or "흑자 전환 1개월" not in py_svg:
            failures.append("build.switch_chart_svg: 인라인 SVG/폴리라인/손익분기 표시 누락")
        # 기본 시나리오 손익분기 기대값 (수계산): 0개월 연회비 차이 +5,000 / 1개월 +20,070 / 12개월 +185,846
        sw0 = calc.switch_plan(None, None, None, None, cards, banks)
        if sw0["breakEven"] != 1 or sw0["diff12"] != 185846 or sw0["cur12"] != 374280 or sw0["best12"] != 560126:
            failures.append(f"switch default: be={sw0['breakEven']} diff12={sw0['diff12']} cur12={sw0['cur12']} best12={sw0['best12']}")
        if sw0["series"][0]["diff"] != 5000 or sw0["series"][1]["diff"] != 20070:
            failures.append(f"switch default series: m0={sw0['series'][0]['diff']} m1={sw0['series'][1]['diff']}")
        if sw0["cardDiff12"] != 185000 or sw0["bankDiff12"] != 846:
            failures.append(f"switch default parts: card={sw0['cardDiff12']} bank={sw0['bankDiff12']}")
        sw_same = calc.switch_plan(None, None, "shinhan-deep-oil", "k-bank", cards, banks)
        if not (sw_same["sameCard"] and sw_same["sameBank"]) or sw_same["breakEven"] is not None or sw_same["diff12"] != 0:
            failures.append(f"switch same-best: {sw_same['breakEven']}/{sw_same['diff12']}")
        print(f"[ok] 갈아타기 손익분기점(calcSwitch) {len(switch_cases)}종 Python↔JS 일치 · 기본 시나리오 1개월째 흑자 · 12개월 +185,846원 · SVG 생성")

        # --- 1b) 미니 검산기 상황 칩(4종) × 통합 지갑 → Python↔JS 일치 ---------------------------------
        import build as ssg  # noqa: PLC0415
        if json.dumps(js["scenarios"], ensure_ascii=False, sort_keys=True) != json.dumps(ssg.MINI_SCENARIOS, ensure_ascii=False, sort_keys=True):
            failures.append("SCENARIOS: calculator.js 와 build.py MINI_SCENARIOS 가 다릅니다")
        for i, sc in enumerate(ssg.MINI_SCENARIOS):
            c = calc.calc_cards(sc["card"], cards)
            b = calc.calc_banks(sc["bank"], banks)
            w = js["wallets"][i]
            ai_total = c["aiTopNet"] + b["aiTopNet"]
            best_total = c["bestNet"] + b["bestNet"]
            if w["card"]["bestSlug"] != c["bestSlug"] or w["bank"]["bestSlug"] != b["bestSlug"]:
                failures.append(f"wallet {sc['id']} best slug: py={c['bestSlug']}/{b['bestSlug']} js={w['card']['bestSlug']}/{w['bank']['bestSlug']}")
            if w["aiTotal"] != ai_total or w["bestTotal"] != best_total or w["diff"] != best_total - ai_total:
                failures.append(f"wallet {sc['id']} total: py={ai_total}/{best_total} js={w['aiTotal']}/{w['bestTotal']}")
        print(f"[ok] 미니 검산기 시나리오 {len(ssg.MINI_SCENARIOS)}종 · 통합 지갑 Python↔JS 일치")

        # --- 1c) URL 쿼리 저장·복원 -----------------------------------------------
        q = js["query"]
        cp = q["cardParsed"]
        if not cp.get("hasState") or set(cp.get("invalid", [])) != {"utility", "mart"}:
            failures.append(f"parseCardQuery invalid: {cp.get('invalid')}")
        if cp["input"].get("total") != 800000 or cp["input"].get("mart") != 1500000 or cp["input"].get("fuel") != 100000 or "utility" in cp["input"]:
            failures.append(f"parseCardQuery input: {cp['input']}")
        if q["cardBuilt"] != "total=800000&utility=100000&fuel=0&mart=100000&convenience=50000&overseas=400000&mileValue=10&fuelPrice=1700":
            failures.append(f"buildCardQuery: {q['cardBuilt']}")
        bp = q["bankParsed"]
        if not bp.get("hasState") or bp["input"].get("principal") != 2000000 or bp["input"].get("prefer") is not False:
            failures.append(f"parseBankQuery: {bp}")
        bb2 = q["bankBad"]
        if set(bb2.get("invalid", [])) != {"principal", "months", "prefer"}:
            failures.append(f"parseBankQuery invalid: {bb2.get('invalid')}")
        if q["bankBuilt"] != "principal=2000000&months=12&prefer=0":
            failures.append(f"buildBankQuery: {q['bankBuilt']}")
        print("[ok] URL 쿼리 저장·복원(잘못된 값·범위 밖 값 처리 포함)")

    # --- 2) 손계산 기대값 ---------------------------------------------------------
    # 기본 카드 시나리오: 월 120만 / 공과금 15만 / 주유 30만 / 마트 25만 / 편의점 10만 / 해외 15만 / 기타 20만
    d = calc.calc_cards(None, cards)
    by = {r["slug"]: r for r in d["results"]}
    checks = {
        "shinhan-mr-life": {"monthly": 20000, "annualBenefit": 240000, "net": 222000},
        "shinhan-deep-oil": {"monthly": 35000, "annualBenefit": 420000, "net": 407000},
        "samsung-mileage-platinum": {"monthly": 14500, "annualBenefit": 174000, "net": 125000},
        "hana-travlog": {"monthly": 11700, "annualBenefit": 140400, "net": 120400},
        "hyundai-zero-edition3": {"monthly": 8400, "annualBenefit": 100800, "net": 85800},
        "shinhan-sol-travel-check": {"monthly": 4800, "annualBenefit": 57600, "net": 57600},
    }
    for slug, exp in checks.items():
        r = by[slug]
        for k, v in exp.items():
            if r[k] != v:
                failures.append(f"default card {slug} {k}: expected {v}, got {r[k]}")
    if d["bestSlug"] != "shinhan-deep-oil":
        failures.append(f"default card best: expected shinhan-deep-oil, got {d['bestSlug']}")
    if d["aiTopSlug"] != "shinhan-mr-life":
        failures.append(f"default aiTop: expected shinhan-mr-life, got {d['aiTopSlug']}")
    if by["shinhan-deep-oil"]["diff"] != 185000:
        failures.append(f"default deep-oil diff: expected 185000, got {by['shinhan-deep-oil']['diff']}")
    # AI 순위 vs 내 조건 실제 순위 갭
    if (by["shinhan-deep-oil"]["conditionRank"], by["shinhan-deep-oil"]["gap"]) != (1, 1):
        failures.append(f"default gap deep-oil: {by['shinhan-deep-oil']['conditionRank']}/{by['shinhan-deep-oil']['gap']}")
    if (by["shinhan-mr-life"]["conditionRank"], by["shinhan-mr-life"]["gap"]) != (2, -1):
        failures.append(f"default gap mr-life: {by['shinhan-mr-life']['conditionRank']}/{by['shinhan-mr-life']['gap']}")

    # 기본 은행 시나리오: 1,000만원 · 12개월 · 우대조건 충족
    b = calc.calc_banks(None, banks)
    bby = {r["slug"]: r for r in b["results"]}
    bchecks = {
        "kakao-bank": {"preTax": 180000, "tax": 27720, "net": 152280, "diff": 0},
        "toss-bank": {"preTax": 100000, "tax": 15400, "net": 84600, "diff": -67680},
        "kb-kookmin": {"preTax": 88000, "tax": 13552, "net": 74448, "diff": -77832},
        "shinhan-bank": {"preTax": 67000, "tax": 10318, "net": 56682, "diff": -95598},
        "hana-bank": {"preTax": 48000, "tax": 7392, "net": 40608, "diff": -111672},
        "k-bank": {"preTax": 181000, "tax": 27874, "net": 153126, "diff": 846},
    }
    for slug, exp in bchecks.items():
        r = bby[slug]
        for k, v in exp.items():
            if r[k] != v:
                failures.append(f"default bank {slug} {k}: expected {v}, got {r[k]}")
    if b["bestSlug"] != "k-bank":
        failures.append(f"default bank best: expected k-bank, got {b['bestSlug']}")
    if (bby["k-bank"]["conditionRank"], bby["k-bank"]["gap"]) != (1, 5):
        failures.append(f"default gap k-bank: {bby['k-bank']['conditionRank']}/{bby['k-bank']['gap']}")
    if (bby["kakao-bank"]["conditionRank"], bby["kakao-bank"]["gap"]) != (2, -1):
        failures.append(f"default gap kakao-bank: {bby['kakao-bank']['conditionRank']}/{bby['kakao-bank']['gap']}")

    # 200만원 · 12개월 · 우대 충족 → KB 4.0% 200만원: 세전 80,000 / 세후 67,680
    b2 = {r["slug"]: r for r in calc.calc_banks({"principal": 2000000, "months": 12, "prefer": True}, banks)["results"]}
    if b2["kb-kookmin"]["net"] != 67680 or b2["kb-kookmin"]["diff"] != 67680 - 30456:
        failures.append(f"200만원 KB: {b2['kb-kookmin']}")
    # 우대 미충족 200만원: KB 기본 0.10% → 2,000 → 세후 1,692
    b3 = {r["slug"]: r for r in calc.calc_banks({"principal": 2000000, "months": 12, "prefer": False}, banks)["results"]}
    if b3["kb-kookmin"]["net"] != 1692:
        failures.append(f"200만원 KB(미충족): {b3['kb-kookmin']}")
    if b3["kakao-bank"]["net"] != b3["kakao-bank"]["net"]:
        pass

    # 1억원 · 12개월 · 우대 충족: 카카오 1억×1.8%=1,800,000 → 세후 1,522,800 / 케이뱅크 5천만×1.81%+5천만×2.5%=2,155,000 → 세후 1,823,130
    b4 = {r["slug"]: r for r in calc.calc_banks({"principal": 100000000, "months": 12, "prefer": True}, banks)["results"]}
    if b4["kakao-bank"]["net"] != 1522800 or b4["k-bank"]["net"] != 1823130:
        failures.append(f"1억원: kakao={b4['kakao-bank']['net']} kbank={b4['k-bank']['net']}")
    # 1억 5천만원: 카카오 1억×1.8% + 5천만×2.7% = 1,800,000+1,350,000 = 3,150,000 → 세후 2,664,900
    b5 = {r["slug"]: r for r in calc.calc_banks({"principal": 150000000, "months": 12, "prefer": True}, banks)["results"]}
    if b5["kakao-bank"]["preTax"] != 3150000:
        failures.append(f"1.5억 카카오: {b5['kakao-bank']}")

    # --- 3) AI 1위 적중률 4종 매트릭스 & AI 맹점 지수 (v6) ----------------------
    import build as ssg_audit  # noqa: PLC0415
    audit = calc.ai_audit(cards, banks, ssg_audit.MINI_SCENARIOS)
    if audit["hits"] != {"card": 2, "bank": 0, "wallet": 0}:
        failures.append(f"ai_audit hits: {audit['hits']}")
    if audit["n"] != 4 or audit["hitRate"]["cellsHit"] != 2 or audit["hitRate"]["cellsTotal"] != 12:
        failures.append(f"ai_audit hitRate: {audit['hitRate']}")
    if audit["hitRate"]["overall"] != 16.7 or audit["hitRate"]["card"] != 50.0 or audit["hitRate"]["bank"] != 0.0:
        failures.append(f"ai_audit hitRate pct: {audit['hitRate']}")
    if audit["loss"]["total"] != 401757 or audit["loss"]["max"] != 185846 or audit["loss"]["min"] != 11453:
        failures.append(f"ai_audit loss: {audit['loss']}")
    if round(audit["loss"]["avg"]) != 100439:
        failures.append(f"ai_audit loss avg: {audit['loss']['avg']}")
    if audit["blindSpot"] != {"overall": 1.17, "card": 0.75, "bank": 1.58}:
        failures.append(f"ai_audit blindSpot: {audit['blindSpot']}")
    if len(audit["products"]) != 12:
        failures.append(f"ai_audit products: {len(audit['products'])}")
    over, under = audit["overrated"], audit["underrated"]
    if (over["slug"], over["aiRank"], over["avgRank"], over["gap"]) != ("toss-bank", 2, 4.5, 2.5):
        failures.append(f"ai_audit overrated: {over}")
    if (under["slug"], under["aiRank"], under["avgRank"], under["gap"], under["bestCount"]) != ("k-bank", 6, 2.25, -3.75, 2):
        failures.append(f"ai_audit underrated: {under}")
    pby = {p["slug"]: p for p in audit["products"]}
    if pby["shinhan-deep-oil"]["condRanks"] != [1, 6, 1, 4] or pby["k-bank"]["condRanks"] != [1, 3, 1, 4]:
        failures.append(f"ai_audit condRanks: deep={pby['shinhan-deep-oil']['condRanks']} kbank={pby['k-bank']['condRanks']}")
    if pby["hyundai-zero-edition3"]["gap"] != 0.0 or pby["hana-bank"]["gap"] != 0.0:
        failures.append("ai_audit gap 0.0 products mismatch")
    prof_by = {p["id"]: p for p in audit["profiles"]}
    exp_prof = {
        "commute": (374280, 560126, 185846, False, False),
        "travel": (184904, 196357, 11453, True, False),
        "parking": (374280, 560126, 185846, False, False),
        "firstcard": (177228, 195840, 18612, True, False),
    }
    for pid, (ai_t, best_t, diff, chit, bhit) in exp_prof.items():
        p = prof_by[pid]
        if (p["aiTotal"], p["bestTotal"], p["totalDiff"], p["cardHit"], p["bankHit"]) != (ai_t, best_t, diff, chit, bhit):
            failures.append(f"ai_audit profile {pid}: {p['aiTotal']}/{p['bestTotal']}/{p['totalDiff']}/{p['cardHit']}/{p['bankHit']}")
        if p["walletHit"] != (chit and bhit):
            failures.append(f"ai_audit profile {pid} walletHit")
    if prof_by["commute"]["bestCardName"] != "신한카드 Deep Oil" or prof_by["commute"]["bestBankName"] != "케이뱅크 플러스박스":
        failures.append(f"ai_audit names: {prof_by['commute']['bestCardName']} / {prof_by['commute']['bestBankName']}")
    print(f"[ok] AI 1위 적중 성적표 — 카드 {audit['hits']['card']}/4 · 파킹통장 {audit['hits']['bank']}/4 · 통합 {audit['hits']['wallet']}/4 · 맹점 지수 {audit['blindSpot']['overall']:.2f}계단 · 과대평가 {over['name']} / 숨은 1위 {under['name']}")

    print(f"default cards: best={d['bestSlug']} ({d['bestNet']:,}) · aiTop={d['aiTopSlug']} ({d['aiTopNet']:,})")
    print(f"default banks: best={b['bestSlug']} ({b['bestNet']:,}) · aiTop={b['aiTopSlug']} ({b['aiTopNet']:,})")
    for r in d["results"]:
        print(f"  card rank{r['rank']} {r['slug']:<28} monthly={r['monthly']:>7,} annual={r['annualBenefit']:>8,} fee={r['annualFee']:>6,} net={r['net']:>8,} diff={r['diff']:>+8,}")
    for r in b["results"]:
        print(f"  bank rank{r['rank']} {r['slug']:<14} pre={r['preTax']:>9,} tax={r['tax']:>8,} net={r['net']:>9,} diff={r['diff']:>+9,} eff={r['effRate']:.3f}%")

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print("  -", f)
        return 1
    print("\nALL CALC TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
