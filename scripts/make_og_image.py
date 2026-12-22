#!/usr/bin/env python3
"""og-image.png (1200×630) 생성 — 종이 영수증 스타일. PIL 필요.

실행: python3 genrank_c15/app/scripts/make_og_image.py
결과: genrank_c15/app/static/og-image.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

APP_DIR = Path(__file__).resolve().parent.parent
OUT = APP_DIR / "static" / "og-image.png"

PAPER = (250, 249, 246)
INK = (28, 25, 23)
FOREST = (19, 78, 74)
BURGUNDY = (159, 18, 57)
MUTED = (87, 83, 78)
RULE = (168, 162, 158)

FONT_CANDIDATES = {
    "sans": [
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ],
    "mono": [
        "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc",
    ],
}


def _font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES[kind]:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    raise FileNotFoundError(f"폰트를 찾을 수 없습니다: {kind}")


def _dash(draw: ImageDraw.ImageDraw, x1: int, x2: int, y: int, color=RULE, dash=10, gap=8, width=2):
    x = x1
    while x < x2:
        draw.line([(x, y), (min(x + dash, x2), y)], fill=color, width=width)
        x += dash + gap


def _load_numbers() -> dict:
    """스냅샷·검증표에서 og-image 문구용 숫자를 읽는다. 없으면 기본값."""
    data = {
        "week": "2026-12-20",
        "verified_on": "2026-12-22",
        "card_top": ("신한카드 Mr.Life", "165.9"),
        "bank_top": ("카카오뱅크", "317.4"),
        "cite_top": ("blog.naver.com", "20건"),
        "official_cards": "10건",
        "official_domain_names": "shinhancard.com · card.kbcard.com",
    }
    try:
        snap = json.loads((APP_DIR / "data" / "genrank_snapshot.json").read_text(encoding="utf-8"))
        terms = json.loads((APP_DIR / "data" / "terms_official.json").read_text(encoding="utf-8"))
        data["week"] = snap["meta"].get("week_start") or data["week"]
        data["verified_on"] = terms["meta"].get("verified_on") or data["verified_on"]

        cc = snap["categories"]["services-financial-creditcards"]
        bb = snap["categories"]["services-financial-banks"]
        c1 = cc["rankings"]["rankings"][0]
        b1 = bb["rankings"]["rankings"][0]
        data["card_top"] = (c1["name"], f"{c1['score']:.1f}")
        data["bank_top"] = (b1["name"], f"{b1['score']:.1f}")

        domains = cc["citations"]["domains"]
        top = domains[0]
        data["cite_top"] = (top["domain"], f"{top['responses']}건")
        off_list = terms["meta"]["official_domains"]["cards"]
        off = [x for x in domains if x["domain"] in off_list]
        data["official_cards"] = f"{sum(x['responses'] for x in off)}건"
        data["official_domain_names"] = " · ".join(x["domain"] for x in off)
    except Exception:  # noqa: BLE001
        pass
    return data


def make(out: Path = OUT, numbers: dict | None = None) -> Path:
    n = numbers or _load_numbers()
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    d.rectangle([36, 36, W - 36, H - 36], outline=INK, width=3)

    grid = 80
    f_kick = _font("mono", 22)
    f_title = _font("sans", 100)
    f_sub = _font("sans", 28)
    f_row_l = _font("sans", 25)
    f_row_r = _font("mono", 25)
    f_row_s = _font("sans", 20)
    f_foot = _font("mono", 19)

    d.text((grid, 66), f"GENRANK 측정 주 {n['week']}  ·  출처: GenRank.com", font=f_kick, fill=FOREST)
    d.text((grid - 4, 98), "AI 1위 영수증", font=f_title, fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((grid, 224), "AI가 1위라고 한 카드·은행, 내 지갑에서도 1위일까", font=f_sub, fill=MUTED)

    top = 282
    _dash(d, grid, W - grid, top, color=INK, dash=14, gap=9, width=3)

    rows = [
        ("신용카드 1위", n["card_top"][0], n["card_top"][1], INK),
        ("은행·뱅킹 1위", n["bank_top"][0], n["bank_top"][1], INK),
        ("AI 인용 출처 1위", n["cite_top"][0], n["cite_top"][1], BURGUNDY),
        ("공식 카드사 사이트 인용", n["official_domain_names"], n["official_cards"], FOREST),
    ]
    y = top + 22
    for label, name, value, color in rows:
        d.text((grid, y), label, font=f_row_l, fill=INK)
        lx = grid + d.textlength(label, font=f_row_l) + 14
        vx = W - grid - d.textlength(value, font=f_row_r)
        _dash(d, int(lx), int(vx - 14), y + 28, color=RULE, dash=3, gap=7, width=2)
        nx = vx - 14 - d.textlength(name, font=f_row_s) - 16
        d.text((nx, y + 3), name, font=f_row_s, fill=MUTED)
        d.text((vx, y), value, font=f_row_r, fill=color)
        y += 48

    _dash(d, grid, W - grid, y + 8, color=INK, dash=14, gap=9, width=3)

    d.text((grid, H - 98), "내 소비·예치금으로 계산하는 카드·파킹통장 손익 영수증", font=f_row_s, fill=INK)
    d.text((grid, H - 62), f"공식 약관 확인일 {n['verified_on']}  ·  GenRank 개발 트랙 출품작", font=f_foot, fill=MUTED)

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    return out


if __name__ == "__main__":
    try:
        path = make()
        print("저장:", path)
    except Exception as exc:  # noqa: BLE001
        print("og-image 생성 실패:", exc, file=sys.stderr)
        raise SystemExit(1)
