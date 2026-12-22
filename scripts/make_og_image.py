#!/usr/bin/env python3
"""og-image.png (1200×630) 생성 — 종이 영수증 스타일. PIL 필요.

- make()                : 대표 og-image.png (static/og-image.png) 생성
- render_page_og(...)   : 페이지별 고유 og:image PNG(1200×630) 생성 — build.py 가 16페이지마다 호출
- make(out, numbers)    : 예전 진입점 호환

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
RULE_SOFT = (214, 211, 209)

FONT_CANDIDATES = {
    "sans": [
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansKR-Regular.otf",
        "/Library/Fonts/Arial Unicode.ttf",
    ],
    "mono": [
        "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansMonoCJK-Regular.ttc",
    ],
}

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def _font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for path in FONT_CANDIDATES[kind]:
        if Path(path).is_file():
            f = ImageFont.truetype(path, size=size)
            _FONT_CACHE[key] = f
            return f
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


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """공백 기준으로 줄바꿈(한 낱말이 너무 길면 글자 단위로 자름)."""
    text = " ".join(str(text).split())
    if not text:
        return [""]
    if draw.textlength(text, font=font) <= max_w:
        return [text]
    lines: list[str] = []
    cur = ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
            cur = ""
        if draw.textlength(word, font=font) <= max_w:
            cur = word
            continue
        piece = ""
        for ch in word:
            if draw.textlength(piece + ch, font=font) <= max_w:
                piece += ch
            else:
                lines.append(piece)
                piece = ch
        cur = piece
    if cur:
        lines.append(cur)
    return lines or [text]


def _fit_block(draw: ImageDraw.ImageDraw, text: str, kind: str, max_w: int,
               sizes: list[int], max_lines: int) -> tuple[ImageFont.FreeTypeFont, int, list[str]]:
    """가장 큰 글자 크기부터 내려가며 max_lines 안에 들어오는 첫 조합을 고른다."""
    for size in sizes:
        f = _font(kind, size)
        lines = _wrap_lines(draw, text, f, max_w)
        if len(lines) <= max_lines:
            return f, size, lines
    size = sizes[-1]
    f = _font(kind, size)
    lines = _wrap_lines(draw, text, f, max_w)[:max_lines]
    lines[-1] = lines[-1].rstrip() + "…"
    return f, size, lines


def render_page_og(out: Path, *, kicker: str, title: str, subtitle: str,
                   rows: list[tuple], foot_left: str, foot_right: str = "",
                   tag: str = "", accent=BURGUNDY) -> Path:
    """페이지별 1200×630 og:image PNG 생성.

    rows: [(label, value, color, note_or_None), ...] 최대 4행
    """
    W, H = 1200, 630
    grid = 80
    max_w = W - grid * 2
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([36, 36, W - 36, H - 36], outline=INK, width=3)

    # 상단 키커 + 페이지 태그
    f_kick = _font("mono", 20)
    d.text((grid, 54), kicker, font=f_kick, fill=FOREST)
    if tag:
        f_tag = _font("mono", 18)
        tw = d.textlength(tag, font=f_tag)
        d.text((W - grid - tw, 56), tag, font=f_tag, fill=MUTED)

    # 제목(최대 2줄, 폭에 맞게 자동 축소)
    title_y = 84
    t_font, t_size, t_lines = _fit_block(d, title, "sans", max_w, [86, 78, 70, 62, 56, 50, 44], 2)
    t_lh = int(round(t_size * 1.12))
    y = title_y
    for ln in t_lines:
        d.text((grid - 2, y), ln, font=t_font, fill=INK, stroke_width=1, stroke_fill=INK)
        y += t_lh

    # 부제(최대 2줄)
    y += 4
    s_font, s_size, s_lines = _fit_block(d, subtitle, "sans", max_w, [24, 22, 20, 18], 2)
    s_lh = int(round(s_size * 1.32))
    for ln in s_lines:
        d.text((grid, y), ln, font=s_font, fill=MUTED)
        y += s_lh

    # 구분선
    rule_y = y + 12
    _dash(d, grid, W - grid, rule_y, color=INK, dash=14, gap=9, width=3)

    # 하단 푸터
    foot_left_y = H - 84
    foot_right_y = H - 54
    rows_top = rule_y + 16
    rows_bottom = foot_left_y - 8
    n = max(len(rows), 1)
    avail = max(rows_bottom - rows_top, n * 34)
    row_h = min(60, avail // n)
    show_note = row_h >= 47 and any(len(r) >= 4 and r[3] for r in rows)

    f_row_l = _font("sans", 22 if row_h >= 44 else 19)
    f_row_r = _font("mono", 22 if row_h >= 44 else 19)
    f_note = _font("sans", 15)
    max_note_w = max_w - 220

    ry = rows_top
    for row in rows:
        label, value, color = row[0], row[1], row[2]
        note = row[3] if len(row) >= 4 else None
        if show_note and note:
            d.text((grid, ry), label, font=f_row_l, fill=INK)
            vw = d.textlength(value, font=f_row_r)
            d.text((W - grid - vw, ry), value, font=f_row_r, fill=color)
            nf = f_note
            note_txt = str(note)
            if d.textlength(note_txt, font=nf) > max_note_w:
                nf = _font("sans", 13)
            if d.textlength(note_txt, font=nf) > max_note_w:
                while len(note_txt) > 1 and d.textlength(note_txt + "…", font=nf) > max_note_w:
                    note_txt = note_txt[:-1]
                note_txt = note_txt.rstrip() + "…"
            nw = d.textlength(note_txt, font=nf)
            d.text((W - grid - nw, ry + 26), note_txt, font=nf, fill=MUTED)
        else:
            ty = ry + max(0, (row_h - 24) // 2 - 2)
            d.text((grid, ty), label, font=f_row_l, fill=INK)
            vw = d.textlength(value, font=f_row_r)
            d.text((W - grid - vw, ty), value, font=f_row_r, fill=color)
        _dash(d, grid, W - grid, ry + row_h - 6, color=RULE_SOFT, dash=3, gap=6, width=1)
        ry += row_h

    f_foot_l = _font("sans", 17)
    foot_l_txt = foot_left
    if d.textlength(foot_l_txt, font=f_foot_l) > max_w:
        f_foot_l = _font("sans", 14)
        while len(foot_l_txt) > 1 and d.textlength(foot_l_txt + "…", font=f_foot_l) > max_w:
            foot_l_txt = foot_l_txt[:-1]
        foot_l_txt = foot_l_txt.rstrip() + "…"
    d.text((grid, foot_left_y), foot_l_txt, font=f_foot_l, fill=INK)
    if foot_right:
        f_foot_r = _font("mono", 15)
        fw = d.textlength(foot_right, font=f_foot_r)
        d.text((W - grid - fw, foot_right_y), foot_right, font=f_foot_r, fill=MUTED)

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    return out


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
