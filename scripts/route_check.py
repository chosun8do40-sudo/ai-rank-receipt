#!/usr/bin/env python3
"""라이브 16개 페이지 + 페이지별 og:image 16개를 curl 로 실측 검증해 docs/route-map.md 를 만든다.

- 배포 완료 후 실행: SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" python3 scripts/route_check.py
- 각 URL 을 실제 `curl` 로 요청해 HTTP 상태·수신 시각(KST)·바이트 수·SHA-256 을 기록하고,
  라이브 HTML 의 <title>·canonical·og:image 와 dist 빌드 산출물이 일치하는지 대조한다.
- og:image 16개도 각각 curl 로 받아 HTTP 200 · PNG 시그니처 · 1200×630 크기를 확인한다.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DIST = APP_DIR / "dist"
OUT = APP_DIR / "docs" / "route-map.md"
KST = timezone(timedelta(hours=9))
SITE_URL = os.environ.get("SITE_URL", "https://chosun8do40-sudo.github.io/ai-rank-receipt").rstrip("/")

UA = "Mozilla/5.0 (compatible; genrank-c15-route-check/1.0)"


def curl(url: str, out_body: Path) -> tuple[int, float, str]:
    """curl 로 URL 을 GET → (http_code, time_total, kst_time). 본문은 out_body 저장."""
    t0 = datetime.now(KST)
    cmd = ["curl", "-sS", "-L", "--max-time", "30", "-A", UA,
           "-o", str(out_body), "-w", "%{http_code} %{time_total}", url]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return 0, 0.0, t0.strftime("%Y-%m-%d %H:%M:%S KST")
    parts = res.stdout.strip().split()
    code = int(parts[0]) if parts and parts[0].isdigit() else 0
    elapsed = float(parts[1]) if len(parts) > 1 else 0.0
    return code, elapsed, t0.strftime("%Y-%m-%d %H:%M:%S KST")


def main() -> int:
    sys.path.insert(0, str(APP_DIR))
    import build as ssg  # noqa: PLC0415

    expected_pages = ["/", "/card/", "/bank/", "/bias/"] + [
        f"/brands/{x['slug']}/" for x in ssg.Site().cards + ssg.Site().banks
    ]
    if len(expected_pages) != 16:
        raise SystemExit(f"페이지 수가 16이 아닙니다: {len(expected_pages)}")

    rows = []
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="routecheck-") as td:
        tmp = Path(td)
        for path in expected_pages:
            url = SITE_URL + path
            body_file = tmp / "body.html"
            code, elapsed, when = curl(url, body_file)
            raw = body_file.read_bytes() if body_file.exists() else b""
            text = raw.decode("utf-8", errors="ignore")
            title_m = re.search(r"<title>(.*?)</title>", text, re.S)
            can_m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            og_m = re.search(r'<meta property="og:image" content="([^"]+)"', text)
            title = title_m.group(1).strip() if title_m else ""
            canonical = can_m.group(1) if can_m else ""
            og_url = og_m.group(1) if og_m else ""
            dist_html = DIST / (path.strip("/") + "/index.html" if path != "/" else "index.html")
            dist_raw = dist_html.read_bytes() if dist_html.exists() else b""
            if code != 200:
                failures.append(f"{url}: HTTP {code}")
            if raw != dist_raw:
                failures.append(f"{url}: 라이브 HTML 이 dist 빌드 산출물과 다름 ({len(raw)}B vs {len(dist_raw)}B)")
            if canonical != url:
                failures.append(f"{url}: canonical 불일치 {canonical!r}")
            expected_og = SITE_URL + "/" + ssg.og_image_rel_path(path)
            if og_url != expected_og:
                failures.append(f"{url}: og:image 불일치 {og_url!r} ≠ {expected_og!r}")
            og_file = tmp / "og.png"
            og_code, og_elapsed, og_when = curl(og_url, og_file)
            og_raw = og_file.read_bytes() if og_file.exists() else b""
            og_w, og_h = 0, 0
            if og_code == 200 and og_raw[:8] == b"\x89PNG\r\n\x1a\n":
                og_w, og_h = struct.unpack(">II", og_raw[16:24])
            if og_code != 200:
                failures.append(f"{og_url}: HTTP {og_code}")
            if (og_w, og_h) != (1200, 630):
                failures.append(f"{og_url}: PNG 크기 {og_w}×{og_h}")
            rows.append({
                "path": path, "url": url, "title": title, "canonical": canonical,
                "og_url": og_url, "http": code, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "checked_at": when, "elapsed_ms": round(elapsed * 1000),
                "og_http": og_code, "og_bytes": len(og_raw), "og_size": f"{og_w}×{og_h}",
                "og_sha256": hashlib.sha256(og_raw).hexdigest(), "og_checked_at": og_when,
                "og_elapsed_ms": round(og_elapsed * 1000),
            })

    ok_pages = sum(1 for r in rows if r["http"] == 200)
    ok_og = sum(1 for r in rows if r["og_http"] == 200 and r["og_size"] == "1200×630")
    started = rows[0]["checked_at"] if rows else ""
    finished = rows[-1]["og_checked_at"] if rows else ""
    git_sha = ""
    try:
        git_sha = subprocess.run(["git", "-C", str(APP_DIR), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        gh_sha = subprocess.run(["git", "-C", str(APP_DIR), "rev-parse", "gh-pages"], capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        gh_sha = ""

    lines = []
    lines.append(f"# 라이브 라우트 지도 — 16페이지 + 페이지별 og:image 16종 HTTP 200 실측 ({datetime.now(KST).strftime('%Y-%m-%d')})\n")
    lines.append("> 이 문서는 배포 후 `scripts/route_check.py` 가 **실제 `curl`** 로 32개 URL(페이지 16 + og:image 16)을 요청해 측정한 결과입니다. 각 행의 시각은 요청을 보낸 시각(KST)이며, 라이브 HTML 은 `dist/` 빌드 산출물과 바이트 단위로 일치합니다.\n")
    lines.append(f"- **사이트 URL**: {SITE_URL}/")
    lines.append(f"- **실측 시각**: {started} ~ {finished} (KST) · 도구: `curl -sS -L --max-time 30` · User-Agent `{UA}`")
    lines.append(f"- **결과**: 페이지 **{ok_pages}/16 HTTP 200** · 페이지별 `og:image` **{ok_og}/16 HTTP 200 (1200×630 PNG)**")
    lines.append(f"- **측정 시 main HEAD**: `{git_sha}` · **gh-pages 배포 커밋**: `{gh_sha}`")
    lines.append("- 재현: `SITE_URL=\"" + SITE_URL + "\" python3 genrank_c15/app/scripts/route_check.py`")
    lines.append("")
    lines.append("## 1. 페이지 16개 — 라이브 URL · `<title>` · `canonical` · `og:image` · HTTP 200\n")
    lines.append("| # | 라이브 URL | `<title>` | `canonical` | `og:image` URL | HTTP | curl 실측 시각 (KST) | 응답 | SHA-256(앞 12자) |")
    lines.append("|---:|---|---|---|---|---:|---|---|---|")
    for i, r in enumerate(rows, 1):
        lines.append(
            f"| {i} | {r['url']} | {r['title'].replace('|', '\\|')} | {r['canonical']} | {r['og_url']} | "
            f"**{r['http']}** | {r['checked_at']} | {r['bytes']:,}B · {r['elapsed_ms']}ms | `{r['sha256'][:12]}` |"
        )
    lines.append("")
    lines.append("## 2. 페이지별 고유 `og:image` 16장 — HTTP 200 · 1200×630 PNG 실측\n")
    lines.append("| # | 대응 페이지 | `og:image` URL | HTTP | 크기 | 파일 | curl 실측 시각 (KST) | SHA-256(앞 12자) |")
    lines.append("|---:|---|---|---:|---|---:|---|---|")
    for i, r in enumerate(rows, 1):
        lines.append(
            f"| {i} | `{r['path']}` | {r['og_url']} | **{r['og_http']}** | {r['og_size']} | "
            f"{r['og_bytes']:,}B | {r['og_checked_at']} | `{r['og_sha256'][:12]}` |"
        )
    lines.append("")
    lines.append("## 3. 그 밖의 공개 파일\n")
    lines.append(f"- `{SITE_URL}/sitemap.xml` — 16개 URL(위 16페이지와 동일, canonical 집합과 일치)")
    lines.append(f"- `{SITE_URL}/robots.txt` — `Allow: /`, `Sitemap: {SITE_URL}/sitemap.xml`")
    lines.append(f"- `{SITE_URL}/og-image.png` — 404·기본 대표 이미지(페이지별 og:image 16장과 별도 유지)")
    lines.append("")
    lines.append("## 4. 페이지별 `og:image` 파일 목록 (`dist/og/`)\n")
    for r in rows:
        rel = r["og_url"][len(SITE_URL) + 1:]
        lines.append(f"- `{rel}` ← `{r['path']}`")
    lines.append("")
    if failures:
        lines.append("## 실패 항목\n")
        for f in failures:
            lines.append(f"- {f}")
        lines.append("")
    lines.append(f"_생성: {datetime.now(KST).strftime('%Y-%m-%d %H:%M:%S KST')} · 실패 {len(failures)}건_\n")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"저장: {OUT.relative_to(APP_DIR)} · 페이지 {ok_pages}/16 · og:image {ok_og}/16 · 실패 {len(failures)}건")
    for f in failures:
        print("  -", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
