#!/usr/bin/env python3
"""GenRank API v2 스냅샷 생성기.

- `GENRANK_API_KEY` 환경변수를 읽어 GenRank API v2 (https://www.genrank.com/api/v2)를 호출한다.
- API 키는 요청 헤더에만 사용하며, 저장 파일·로그 어디에도 기록하지 않는다.
- 결과: genrank_c15/app/data/genrank_snapshot.json

사용:
    GENRANK_API_KEY="..." python3 genrank_c15/app/scripts/fetch_genrank.py
    (vault 를 쓰는 환경에서는 `GENRANK_API_KEY="$GENRANK_API_KEY" python3 ...`)

환경변수(선택):
    GENRANK_API_BASE       기본값 https://www.genrank.com/api/v2
    GENRANK_LANGUAGE       기본값 ko
    GENRANK_RANK_LIMIT     기본값 20  (rankings 상위 N)
    GENRANK_CIT_LIMIT      기본값 20  (citations 도메인 N)
    GENRANK_CIT_URLS       기본값 3   (도메인별 예시 URL N)
    GENRANK_OUT            기본값 <app>/data/genrank_snapshot.json
"""

from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_BASE = os.environ.get("GENRANK_API_BASE", "https://www.genrank.com/api/v2").rstrip("/")
LANGUAGE = os.environ.get("GENRANK_LANGUAGE", "ko")
RANK_LIMIT = int(os.environ.get("GENRANK_RANK_LIMIT", "20"))
CIT_LIMIT = int(os.environ.get("GENRANK_CIT_LIMIT", "20"))
CIT_URLS = int(os.environ.get("GENRANK_CIT_URLS", "3"))
USER_AGENT = "genrank-c15-ssg/1.0 (+https://www.genrank.com/ko-kr/contest)"

APP_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = Path(os.environ.get("GENRANK_OUT", APP_DIR / "data" / "genrank_snapshot.json"))

CATEGORIES = [
    "services-financial-creditcards",
    "services-financial-banks",
]


class ApiError(RuntimeError):
    pass


def _get(path: str, params: dict | None = None, *, retries: int = 4, timeout: int = 30) -> dict:
    """GET {API_BASE}{path}?params with Bearer token from the environment.

    - 429/5xx 와 타임아웃·네트워크 오류: 지수 백오프로 재시도(최대 retries 회)
    - JSON 이 아닌 응답, 빈 본문은 ApiError 로 알린다.
    """
    api_key = os.environ.get("GENRANK_API_KEY")
    if not api_key:
        raise SystemExit(
            "GENRANK_API_KEY 환경변수가 없습니다. "
            '`GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/fetch_genrank.py` 로 실행하세요.'
        )

    url = f"{API_BASE}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                charset = resp.headers.get_content_charset() or "utf-8"
                raw = resp.read()
                if not raw or not raw.strip():
                    raise ApiError(f"GET {path} → 빈 응답(HTTP {resp.status})")
                try:
                    data = json.loads(raw.decode(charset))
                except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                    raise ApiError(f"GET {path} → JSON 파싱 실패: {exc}") from None
                if not isinstance(data, dict):
                    raise ApiError(f"GET {path} → 예상하지 못한 응답 형식({type(data).__name__})")
                return data
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = 2 ** attempt
                print(f"  · HTTP {exc.code} — {wait}s 후 재시도 ({attempt}/{retries})", file=sys.stderr)
                time.sleep(wait)
                continue
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:200]
            except Exception:  # noqa: BLE001
                pass
            hint = " (API 키·권한·요청 한도를 확인하세요)" if exc.code in (401, 403, 429) else ""
            raise ApiError(f"GET {path} → HTTP {exc.code} {detail}{hint}") from None
        except urllib.error.URLError as exc:
            last_err = exc
            if attempt < retries:
                wait = 2 ** attempt
                print(f"  · 네트워크 오류({exc.reason}) — {wait}s 후 재시도 ({attempt}/{retries})", file=sys.stderr)
                time.sleep(wait)
                continue
            raise ApiError(f"GET {path} → 연결 실패: {exc.reason}") from None
        except (TimeoutError, socket.timeout) as exc:  # noqa: UP041
            last_err = exc
            if attempt < retries:
                wait = 2 ** attempt
                print(f"  · 응답 시간 초과({timeout}s) — {wait}s 후 재시도 ({attempt}/{retries})", file=sys.stderr)
                time.sleep(wait)
                continue
            raise ApiError(f"GET {path} → 응답 시간 초과({timeout}s, {retries}회 시도)") from None

    raise ApiError(f"GET {path} → {last_err}")


def build_snapshot() -> dict:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    print("· /runs")
    runs = _get("/runs", {"language": LANGUAGE})
    time.sleep(0.4)

    categories: dict[str, dict] = {}
    for key in CATEGORIES:
        print(f"· /categories/{key}/rankings")
        rankings = _get(
            f"/categories/{key}/rankings",
            {"language": LANGUAGE, "limit": RANK_LIMIT},
        )
        time.sleep(0.4)
        print(f"· /categories/{key}/questions")
        questions = _get(
            f"/categories/{key}/questions",
            {"language": LANGUAGE, "limit": 20},
        )
        time.sleep(0.4)
        print(f"· /categories/{key}/citations")
        citations = _get(
            f"/categories/{key}/citations",
            {"language": LANGUAGE, "limit": CIT_LIMIT, "urls": CIT_URLS},
        )
        time.sleep(0.4)

        if not isinstance(rankings.get("rankings"), list) or not rankings["rankings"]:
            raise ApiError(f"{key}: rankings 응답이 비어 있습니다.")
        if not isinstance(questions.get("questions"), list) or not questions["questions"]:
            raise ApiError(f"{key}: questions 응답이 비어 있습니다.")
        if not isinstance(citations.get("domains"), list) or not citations["domains"]:
            raise ApiError(f"{key}: citations 응답의 domains 가 비어 있습니다.")
        missing = [r.get("name") for r in rankings["rankings"] if r.get("rank") is None or r.get("score") is None]
        if missing:
            raise ApiError(f"{key}: rankings 응답에 rank/score 가 없는 항목: {missing[:3]}")

        categories[key] = {
            "rankings": rankings,
            "questions": questions,
            "citations": citations,
        }

    # 최신 측정 주: 완료된 run 중 가장 최근 week_start
    completed = [
        r for r in runs.get("runs", [])
        if r.get("status") == "completed" and r.get("week_start")
    ]
    if not completed:
        raise ApiError("/runs 응답에 completed 상태의 측정 주가 없습니다.")
    completed.sort(key=lambda r: r["week_start"], reverse=True)
    latest_week = completed[0]["week_start"]
    prev_week = completed[1]["week_start"] if len(completed) > 1 else None

    for key, payload in categories.items():
        wk = payload["rankings"].get("week_start")
        if latest_week and wk != latest_week:
            print(f"  ! {key} rankings week_start={wk} (latest run {latest_week})", file=sys.stderr)

    snapshot = {
        "meta": {
            "source": "GenRank.com API v2",
            "api_base": API_BASE,
            "api_version": "v2",
            "language": LANGUAGE,
            "fetched_at": now,
            "week_start": latest_week,
            "previous_week": prev_week,
            "category_keys": CATEGORIES,
            "rank_limit": RANK_LIMIT,
            "citation_limit": CIT_LIMIT,
            "citation_urls": CIT_URLS,
            "note": "공개 GenRank API v2 응답을 그대로 저장한 스냅샷입니다. API 키는 포함되지 않습니다.",
        },
        "runs": runs,
        "categories": categories,
    }
    return snapshot


def main() -> None:
    try:
        snapshot = build_snapshot()
    except ApiError as exc:
        print(f"\n[오류] GenRank API v2 스냅샷을 갱신하지 못했습니다: {exc}", file=sys.stderr)
        print("  기존 data/genrank_snapshot.json 은 그대로 두었습니다. 잠시 후 다시 실행하세요.", file=sys.stderr)
        raise SystemExit(1) from None
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT_PATH.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    tmp.replace(OUT_PATH)

    meta = snapshot["meta"]
    print(f"저장: {OUT_PATH}")
    print(f"  측정 주: {meta['week_start']} (전주 {meta['previous_week']}) · fetched_at {meta['fetched_at']}")
    for key, payload in snapshot["categories"].items():
        rk = payload["rankings"]
        cits = payload["citations"]
        print(
            f"  - {key}: rankings {len(rk.get('rankings', []))}개 (total {rk.get('total')}) · "
            f"questions {len(payload['questions'].get('questions', []))}개 · "
            f"citation domains {len(cits.get('domains', []))}개"
        )
        for r in rk.get("rankings", [])[:6]:
            print(f"      {r['rank']:>2}. {r['name']} ({r['score']:.1f}, prev {r.get('previous_rank')})")


if __name__ == "__main__":
    main()
