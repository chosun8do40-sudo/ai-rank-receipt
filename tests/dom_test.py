#!/usr/bin/env python3
"""빌드된 dist/card/index.html · dist/bank/index.html 의 인라인 JS를
미니 DOM 스텁(Node)에서 실행해 입력 변경 → DOM 출력이 Python 계산과 같은지 대조한다.

실행: python3 genrank_c15/app/tests/dom_test.py
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from lxml import html as LH

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(APP_DIR / "scripts"))

import build as ssg  # noqa: E402
import calc  # noqa: E402

TESTS_DIR = Path(__file__).resolve().parent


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


def dom_snapshot(html_path: Path) -> dict:
    tree = LH.parse(str(html_path))
    root = tree.getroot()
    elems = [el for el in root.iter() if isinstance(el.tag, str)]
    idx = {id(el): i for i, el in enumerate(elems)}
    nodes = []
    scripts = []
    for el in elems:
        parent = el.getparent()
        attrs = {k: v for k, v in el.attrib.items()}
        raw_text = el.text or ""
        nodes.append({
            "tag": el.tag,
            "attrs": attrs,
            "text": raw_text if el.tag in ("script", "style") else raw_text.strip(),
            "parent": idx.get(id(parent), -1) if parent is not None else -1,
        })
        if (el.tag == "script" and "src" not in attrs
                and attrs.get("type", "text/javascript") in ("text/javascript", "application/javascript", "module")):
            scripts.append(raw_text)
    return {"nodes": nodes, "scripts": scripts}


def expect_cards(desc: str, scenario: dict, cards: list[dict]) -> dict:
    out = calc.calc_cards(scenario, cards)
    by_slug = {c["slug"]: c for c in cards}
    return {
        "desc": desc,
        "input": out["input"],
        "bestNet": out["bestNet"],
        "bestName": by_slug[out["bestSlug"]]["display_name"],
        "gaps": {r["slug"]: ssg.gap_label(r["rank"], r["conditionRank"])[0] for r in out["results"]},
        "states": {"empty": out["input"]["effectiveTotal"] <= 0,
                   "below": 0 < out["input"]["effectiveTotal"] < 300000},
        "results": [
            {
                "slug": r["slug"],
                "isBest": r["slug"] == out["bestSlug"],
                "fields": {
                    "annualBenefit": ssg.won(r["annualBenefit"]),
                    "annualFee": "−" + ssg.won(r["annualFee"]),
                    "net": ssg.won(r["net"]),
                    "diff": ssg.signed_won(r["diff"]),
                },
                "lines": [{"label": ln["label"], "amount": ln["amount"]} for ln in r["lines"]],
            }
            for r in out["results"]
        ],
    }


def expect_banks(desc: str, scenario: dict, banks: list[dict]) -> dict:
    out = calc.calc_banks(scenario, banks)
    by_slug = {b["slug"]: b for b in banks}
    results = []
    for r in out["results"]:
        bank = by_slug[r["slug"]]
        r2 = dict(r)
        r2["lines"] = ssg.bank_tier_lines(r, out["input"])
        results.append({
            "slug": r["slug"],
            "isBest": r["slug"] == out["bestSlug"],
            "fields": {
                "effRate": f"{r['effRate']:.3f}%",
                "preTax": ssg.won(r["preTax"]),
                "tax": "−" + ssg.won(r["tax"]),
                "net": ssg.won(r["net"]),
                "diff": ssg.signed_won(r["diff"]),
                "applied": ssg.applied_text(r, bank),
            },
            "lines": [{"label": ln["label"], "amount": ln["amount"]} for ln in r2["lines"]],
        })
    return {
        "desc": desc,
        "input": out["input"],
        "days": out["input"]["days"],
        "bestNet": out["bestNet"],
        "bestName": f"{by_slug[out['bestSlug']]['display_name']} {by_slug[out['bestSlug']]['product_name']}",
        "gaps": {r["slug"]: ssg.gap_label(r["rank"], r["conditionRank"])[0] for r in out["results"]},
        "states": {"empty": out["input"]["principal"] <= 0,
                   "protect": out["input"]["principal"] > 100000000},
        "results": results,
    }


def run_dom(page: str, html_path: Path, expect_steps: list[dict]) -> int:
    node = find_node()
    if not node:
        print(f"[skip] node 없음 — {page} DOM 테스트")
        return 0
    snap = dom_snapshot(html_path)
    snap["page"] = page
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        snap_path = td / "snap.json"
        exp_path = td / "expect.json"
        snap_path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        exp_path.write_text(json.dumps({"steps": expect_steps}, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [node, str(TESTS_DIR / "dom_runner.js"), str(snap_path), str(APP_DIR / "static" / "calculator.js"), str(exp_path)],
            capture_output=True, text=True, timeout=120,
        )
        if proc.returncode != 0:
            print(proc.stdout.strip())
            print(proc.stderr.strip())
            return 1
        print(proc.stdout.strip())
    return 0


def main() -> int:
    site = ssg.Site()
    dist = APP_DIR / "dist"
    if not (dist / "card" / "index.html").exists():
        raise SystemExit("dist 가 없습니다. 먼저 python3 genrank_c15/app/build.py 를 실행하세요.")

    rc = 0
    # ── 카드 페이지 ──
    scenarios = [
        ("initial", None, {}),
        ("utility=500000", {"type": "set", "attr": "data-num", "name": "utility", "value": "500000"},
         {"utility": 500000}),
        ("fuel=600000(range)", {"type": "set", "attr": "data-range", "name": "fuel", "value": "600000"},
         {"utility": 500000, "fuel": 600000}),
        ("mileValue=20", {"type": "set", "attr": "data-num", "name": "mileValue", "value": "20"},
         {"utility": 500000, "fuel": 600000, "mileValue": 20}),
        ("total=100000(합계 경고)", {"type": "set", "attr": "data-num", "name": "total", "value": "100000"},
         {"utility": 500000, "fuel": 600000, "mileValue": 20, "total": 100000}),
        ("reset", {"type": "click", "selector": "[data-reset]"}, {}),
        # 빈 결과(모든 항목 0원) → 안내 패널 표시
        ("total=0", {"type": "set", "attr": "data-num", "name": "total", "value": "0"}, {"total": 0}),
        ("utility=0", {"type": "set", "attr": "data-num", "name": "utility", "value": "0"}, {"total": 0, "utility": 0}),
        ("fuel=0", {"type": "set", "attr": "data-num", "name": "fuel", "value": "0"}, {"total": 0, "utility": 0, "fuel": 0}),
        ("mart=0", {"type": "set", "attr": "data-num", "name": "mart", "value": "0"}, {"total": 0, "utility": 0, "fuel": 0, "mart": 0}),
        ("convenience=0", {"type": "set", "attr": "data-num", "name": "convenience", "value": "0"},
         {"total": 0, "utility": 0, "fuel": 0, "mart": 0, "convenience": 0}),
        ("overseas=0(빈 상태)", {"type": "set", "attr": "data-num", "name": "overseas", "value": "0"},
         {"total": 0, "utility": 0, "fuel": 0, "mart": 0, "convenience": 0, "overseas": 0}),
        ("total=200000(30만원 미만)", {"type": "set", "attr": "data-num", "name": "total", "value": "200000"},
         {"total": 200000, "utility": 0, "fuel": 0, "mart": 0, "convenience": 0, "overseas": 0}),
        ("reset", {"type": "click", "selector": "[data-reset]"}, {}),
    ]
    card_expect = []
    for desc, action, sc in scenarios:
        exp = expect_cards(desc, sc, site.cards)
        exp["action"] = action
        card_expect.append(exp)
    rc |= run_dom("card", dist / "card" / "index.html", card_expect)

    # ── 은행 페이지 ──
    bank_scenarios = [
        ("initial", None, {}),
        ("우대조건 해제", {"type": "toggle", "id": "chk-prefer", "value": False}, {"prefer": False}),
        ("예치금 200만원", {"type": "click", "selector": '[data-principal="2000000"]'}, {"principal": 2000000, "prefer": False}),
        ("우대조건 재충족", {"type": "toggle", "id": "chk-prefer", "value": True}, {"principal": 2000000, "prefer": True}),
        ("예치기간 6개월", {"type": "set", "attr": "data-num", "name": "months", "value": "6"}, {"principal": 2000000, "months": 6, "prefer": True}),
        ("reset", {"type": "click", "selector": "[data-reset]"}, {}),
        ("예치금 0원(빈 상태)", {"type": "set", "attr": "data-num", "name": "principal", "value": "0"}, {"principal": 0}),
        ("예치금 1.5억(예금자보호 경고)", {"type": "set", "attr": "data-num", "name": "principal", "value": "150000000"}, {"principal": 150000000}),
        ("reset", {"type": "click", "selector": "[data-reset]"}, {}),
    ]
    bank_expect = []
    for desc, action, sc in bank_scenarios:
        exp = expect_banks(desc, sc, site.banks)
        exp["action"] = action
        bank_expect.append(exp)
    rc |= run_dom("bank", dist / "bank" / "index.html", bank_expect)

    # ── 홈 첫 화면 미니 검산기 (상황 칩 4종 → 통합 지갑 계산) ──
    site = ssg.Site()
    terms = json.loads((APP_DIR / "data" / "terms_official.json").read_text(encoding="utf-8"))
    ck_len = {c["slug"]: len(c["checklist"]) for c in terms["cards"]}
    ck_len_bank = {b["slug"]: len(b["checklist"]) for b in terms["banks"]}
    card_by_slug = {c["slug"]: c for c in site.cards}
    bank_by_slug = {b["slug"]: b for b in site.banks}
    home_expect = []
    for desc, action, sid, cur in [
        ("initial(commute)", None, "commute", {}),
        ("chip travel", {"type": "click", "selector": '[data-scenario="travel"]'}, "travel", {}),
        ("chip parking", {"type": "click", "selector": '[data-scenario="parking"]'}, "parking", {}),
        ("chip firstcard", {"type": "click", "selector": '[data-scenario="firstcard"]'}, "firstcard", {}),
        ("chip commute", {"type": "click", "selector": '[data-scenario="commute"]'}, "commute", {}),
        ("select current card samsung", {"type": "select", "attr": "data-cur-card", "value": "samsung-mileage-platinum"},
         "commute", {"curCard": "samsung-mileage-platinum"}),
        ("select current bank kb", {"type": "select", "attr": "data-cur-bank", "value": "kb-kookmin"},
         "commute", {"curCard": "samsung-mileage-platinum", "curBank": "kb-kookmin"}),
        ("select current = best (deep-oil)", {"type": "select", "attr": "data-cur-card", "value": "shinhan-deep-oil"},
         "commute", {"curCard": "shinhan-deep-oil", "curBank": "kb-kookmin"}),
        ("select current = best (k-bank)", {"type": "select", "attr": "data-cur-bank", "value": "k-bank"},
         "commute", {"curCard": "shinhan-deep-oil", "curBank": "k-bank"}),
        ("select back to AI top", {"type": "select", "attr": "data-cur-card", "value": "shinhan-mr-life"},
         "commute", {"curCard": "shinhan-mr-life", "curBank": "k-bank"}),
        ("select bank back to AI top", {"type": "select", "attr": "data-cur-bank", "value": "kakao-bank"},
         "commute", {}),
    ]:
        sc = next(x for x in ssg.MINI_SCENARIOS if x["id"] == sid)
        v = ssg.wallet_view(site, sc)
        sw = ssg.calc.switch_plan(sc["card"], sc["bank"], cur.get("curCard"), cur.get("curBank"), site.cards, site.banks)
        ai_card = next(c for c in site.cards if c["display_name"] == v["aiCardName"])
        best_card = card_by_slug[v["bestCardSlug"]]
        ai_bank = next(b for b in site.banks if b["full_name"] == v["aiBankName"])
        best_bank = bank_by_slug[v["bestBankSlug"]]
        cur_card = card_by_slug[sw["curCardSlug"]]
        cur_bank = bank_by_slug[sw["curBankSlug"]]
        home_expect.append({
            "desc": desc,
            "action": action,
            "outs": {
                "scVerdict": v["verdict"], "scCond": v["cond"], "scReason": v["reason"],
                "scAiCardName": v["aiCardName"], "scAiCardNet": ssg.won(v["aiCardNet"]),
                "scBestCardName": v["bestCardName"], "scBestCardNet": ssg.won(v["bestCardNet"]),
                "scCardDiff": ssg.signed_won(v["cardDiff"]),
                "scAiBankName": v["aiBankName"], "scAiBankNet": ssg.won(v["aiBankNet"]),
                "scBestBankName": v["bestBankName"], "scBestBankNet": ssg.won(v["bestBankNet"]),
                "scBankDiff": ssg.signed_won(v["bankDiff"]),
                "scAiTotalNet": ssg.won(v["aiTotal"]), "scBestTotalNet": ssg.won(v["bestTotal"]),
                "scTotalDiff": ssg.signed_won(v["totalDiff"]),
                "receiptCond": ssg.receipt_cond_short(sc),
                "receiptLoss": ssg.signed_won(v["totalDiff"]),
                "receiptLossTitle": ssg.won(v["totalDiff"]),
                "receiptWhy": ssg.receipt_why_text(ai_card["display_name"], ai_bank["full_name"], best_card["display_name"], best_bank["full_name"], v["totalDiff"]),
                "receiptNow": ssg.receipt_now_text(best_card["display_name"], best_bank["full_name"], cur_card["display_name"], cur_bank["full_name"], sw),
                "rcAiCardName": v["aiCardName"], "rcAiCardNet": ssg.won(v["aiCardNet"]),
                "rcAiBankName": v["aiBankName"], "rcAiBankNet": ssg.won(v["aiBankNet"]),
                "rcBestCardName": v["bestCardName"], "rcBestCardNet": ssg.won(v["bestCardNet"]),
                "rcBestBankName": v["bestBankName"], "rcBestBankNet": ssg.won(v["bestBankNet"]),
                "officialName": best_card["display_name"],
                "ckTitle": best_card["display_name"] + " · " + best_bank["full_name"],
                "swVerdict": ssg.switch_verdict_sentence(sw),
                "swBreak": "손익분기점: " + ssg.break_even_sentence(sw),
                "swCurLegend": ssg.won(sw["cur12"]), "swBestLegend": ssg.won(sw["best12"]),
            },
            "visibleGroup": v["bestCardSlug"] + "," + v["bestBankSlug"],
            "ckCount": f"· 0 / {ck_len[v['bestCardSlug']] + ck_len_bank[v['bestBankSlug']]} 확인",
        })
    # ── v9: 10초 진단 게임 (g1·g2 선택 → 직감 적중 배지 · dxReveal) ──
    api_rep = ssg.api_only_report(site)

    def dx_expect(sid: str, g1: str, g2: str) -> dict:
        sc = next(x for x in ssg.MINI_SCENARIOS if x["id"] == sid)
        v = ssg.wallet_view(site, sc)
        card_hit = v["bestCardSlug"] == v["aiCardSlug"]
        bank_hit = v["bestBankSlug"] == v["aiBankSlug"]
        correct1 = "same" if (card_hit and bank_hit) else "diff"
        correct2 = api_rep["q3_answer"]
        answered = bool(g1 or g2)
        hits = (1 if g1 == correct1 else 0) + (1 if g2 == correct2 else 0)
        if not answered:
            badge = "직감 대기 중"
            desc = "2·3번을 찍으면 2점 만점 적중 배지 — 실측·영수증은 기본 시나리오로 먼저 열려 있습니다."
        elif hits == 2:
            badge = "직감 적중 2/2"
            desc = "AI 오추천을 정확히 눈치채셨습니다 — AI 1위 조합은 실제 1위가 아닙니다."
        elif hits == 1:
            badge = "직감 적중 1/2"
            desc = "절반은 맞혔습니다 — 나머지 한 문항이 함정입니다."
        else:
            badge = "직감 적중 0/2"
            desc = "AI에 속을 뻔했어요 (0/2) — AI 1위를 그대로 믿으면 안 됩니다."
        return {"dxBadge": badge, "dxDesc": desc, "dxReveal": ssg.dx_reveal_text(v, api_rep)}

    for desc, action, sid, g1, g2 in [
        ("dx 초기(대기)", None, "commute", "", ""),
        ("dx g1=diff", {"type": "click", "selector": '[data-dx-g1="diff"]'}, "commute", "diff", ""),
        ("dx g2=naver → 2/2", {"type": "click", "selector": '[data-dx-g2="naver"]'}, "commute", "diff", "naver"),
        ("dx g1=same → 1/2", {"type": "click", "selector": '[data-dx-g1="same"]'}, "commute", "same", "naver"),
        ("dx g2=official → 0/2", {"type": "click", "selector": '[data-dx-g2="official"]'}, "commute", "same", "official"),
        ("dx chip firstcard → 정답 문장 갱신", {"type": "click", "selector": '[data-scenario="firstcard"]'}, "firstcard", "same", "official"),
    ]:
        home_expect.append({"desc": desc, "action": action, "outs": dx_expect(sid, g1, g2)})

    rc |= run_dom("home", dist / "index.html", home_expect)
    if rc == 0:
        print("DOM 테스트 통과")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
