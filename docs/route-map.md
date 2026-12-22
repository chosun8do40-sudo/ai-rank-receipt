# 라이브 라우트 지도 — 16페이지 + 페이지별 og:image 16종 HTTP 200 실측 (2026-12-22)

> 이 문서는 배포 후 `scripts/route_check.py` 가 **실제 `curl`** 로 32개 URL(페이지 16 + og:image 16)을 요청해 측정한 결과입니다. 각 행의 시각은 요청을 보낸 시각(KST)이며, 라이브 HTML 은 `dist/` 빌드 산출물과 바이트 단위로 일치합니다.

- **사이트 URL**: https://chosun8do40-sudo.github.io/ai-rank-receipt/
- **실측 시각**: 2026-12-22 13:41:00 KST ~ 2026-12-22 13:41:05 KST (KST) · 도구: `curl -sS -L --max-time 30` · User-Agent `Mozilla/5.0 (compatible; genrank-c15-route-check/1.0)`
- **결과**: 페이지 **16/16 HTTP 200** · 페이지별 `og:image` **16/16 HTTP 200 (1200×630 PNG)**
- **측정 시 main HEAD**: `3e6463fb0237df319f5b0999209c622f49482772` · **gh-pages 배포 커밋**: `e0ed3617f1eda21b18a7e6ba8103d9313d66bc46`
- 재현: `SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" python3 genrank_c15/app/scripts/route_check.py`

## 1. 페이지 16개 — 라이브 URL · `<title>` · `canonical` · `og:image` · HTTP 200

| # | 라이브 URL | `<title>` | `canonical` | `og:image` URL | HTTP | curl 실측 시각 (KST) | 응답 | SHA-256(앞 12자) |
|---:|---|---|---|---|---:|---|---|---|
| 1 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | AI 인용 편향 역추적 — AI 1위 영수증 · 내 지갑 실전 검증기 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 2026-12-22 13:41:00 KST | 115,762B · 67ms | `78bea83126e1` |
| 2 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | 카드 손익 영수증 — 내 월 소비로 AI 1위 카드 검산 \| AI 1위 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 2026-12-22 13:41:00 KST | 58,625B · 161ms | `c3bfe079fbb3` |
| 3 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | 예치금 이자 영수증 — 내 예치금으로 AI 1위 파킹통장 검산 \| AI 1위 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 2026-12-22 13:41:00 KST | 55,177B · 123ms | `5feeb3219133` |
| 4 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | AI 인용 편향 역추적 리포트 — AI는 어디를 읽고 1위를 골랐나 \| AI 1위 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 2026-12-22 13:41:01 KST | 154,278B · 67ms | `2b0c9087f4d3` |
| 5 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | 신한카드 Mr.Life — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 2026-12-22 13:41:01 KST | 16,861B · 115ms | `3bd52f0384f7` |
| 6 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | 신한카드 Deep Oil — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 2026-12-22 13:41:01 KST | 16,546B · 115ms | `3a5e95dc650d` |
| 7 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | 삼성카드 &amp; MILEAGE PLATINUM (스카이패스) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 2026-12-22 13:41:02 KST | 17,542B · 127ms | `5de852f7b1a4` |
| 8 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | 하나 트래블로그 (트래블로그 신용카드) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 2026-12-22 13:41:02 KST | 18,832B · 115ms | `f202369e9ba6` |
| 9 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | 현대카드 ZERO Edition3 (할인형) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 2026-12-22 13:41:02 KST | 16,521B · 115ms | `7b78a70482b2` |
| 10 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | 신한카드 SOL트래블 체크 — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 2026-12-22 13:41:02 KST | 17,894B · 130ms | `03ec14044e54` |
| 11 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | 카카오뱅크 세이프박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 2026-12-22 13:41:03 KST | 15,471B · 198ms | `4b1c0f189d3e` |
| 12 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | 토스뱅크 토스뱅크 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 2026-12-22 13:41:03 KST | 15,035B · 147ms | `77c90d4e120c` |
| 13 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | KB국민은행 모니모 KB 매일이자 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 2026-12-22 13:41:03 KST | 16,986B · 137ms | `648a7f3aff1f` |
| 14 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | 신한은행 신한 슈퍼SOL 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 2026-12-22 13:41:04 KST | 17,354B · 198ms | `26bb50a7bfff` |
| 15 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | 하나은행 달달 하나 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 2026-12-22 13:41:04 KST | 15,981B · 330ms | `dab2b64f18f0` |
| 16 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | 케이뱅크 플러스박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 2026-12-22 13:41:05 KST | 15,081B · 473ms | `4cb6ebb87f38` |

## 2. 페이지별 고유 `og:image` 16장 — HTTP 200 · 1200×630 PNG 실측

| # | 대응 페이지 | `og:image` URL | HTTP | 크기 | 파일 | curl 실측 시각 (KST) | SHA-256(앞 12자) |
|---:|---|---|---:|---|---:|---|---|
| 1 | `/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 1200×630 | 83,594B | 2026-12-22 13:41:00 KST | `a2f213addfe4` |
| 2 | `/card/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 1200×630 | 77,436B | 2026-12-22 13:41:00 KST | `20b8706d11a9` |
| 3 | `/bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 1200×630 | 81,623B | 2026-12-22 13:41:01 KST | `2a8bd5ff50d9` |
| 4 | `/bias/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 1200×630 | 87,221B | 2026-12-22 13:41:01 KST | `07e5666485e9` |
| 5 | `/brands/shinhan-mr-life/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 1200×630 | 71,959B | 2026-12-22 13:41:01 KST | `e1d83e44bf72` |
| 6 | `/brands/shinhan-deep-oil/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 1200×630 | 80,222B | 2026-12-22 13:41:01 KST | `5bd0faf9c828` |
| 7 | `/brands/samsung-mileage-platinum/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 1200×630 | 92,920B | 2026-12-22 13:41:02 KST | `8aac365b7c78` |
| 8 | `/brands/hana-travlog/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 1200×630 | 79,828B | 2026-12-22 13:41:02 KST | `c61939f2dafb` |
| 9 | `/brands/hyundai-zero-edition3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 1200×630 | 92,348B | 2026-12-22 13:41:02 KST | `b31da8e738f6` |
| 10 | `/brands/shinhan-sol-travel-check/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 1200×630 | 82,073B | 2026-12-22 13:41:02 KST | `670b586f84de` |
| 11 | `/brands/kakao-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 1200×630 | 69,939B | 2026-12-22 13:41:03 KST | `95630f655827` |
| 12 | `/brands/toss-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 1200×630 | 59,038B | 2026-12-22 13:41:03 KST | `1bb257d82ae5` |
| 13 | `/brands/kb-kookmin/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 1200×630 | 70,919B | 2026-12-22 13:41:03 KST | `a16398856a1f` |
| 14 | `/brands/shinhan-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 1200×630 | 69,278B | 2026-12-22 13:41:04 KST | `a984670f03fa` |
| 15 | `/brands/hana-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 1200×630 | 64,737B | 2026-12-22 13:41:04 KST | `94cd9fca28ed` |
| 16 | `/brands/k-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 1200×630 | 66,988B | 2026-12-22 13:41:05 KST | `f83ba60ac94b` |

## 3. 그 밖의 공개 파일

- `https://chosun8do40-sudo.github.io/ai-rank-receipt/sitemap.xml` — 16개 URL(위 16페이지와 동일, canonical 집합과 일치)
- `https://chosun8do40-sudo.github.io/ai-rank-receipt/robots.txt` — `Allow: /`, `Sitemap: https://chosun8do40-sudo.github.io/ai-rank-receipt/sitemap.xml`
- `https://chosun8do40-sudo.github.io/ai-rank-receipt/og-image.png` — 404·기본 대표 이미지(페이지별 og:image 16장과 별도 유지)

## 4. 페이지별 `og:image` 파일 목록 (`dist/og/`)

- `og/og-home.png` ← `/`
- `og/og-card.png` ← `/card/`
- `og/og-bank.png` ← `/bank/`
- `og/og-bias.png` ← `/bias/`
- `og/og-brand-shinhan-mr-life.png` ← `/brands/shinhan-mr-life/`
- `og/og-brand-shinhan-deep-oil.png` ← `/brands/shinhan-deep-oil/`
- `og/og-brand-samsung-mileage-platinum.png` ← `/brands/samsung-mileage-platinum/`
- `og/og-brand-hana-travlog.png` ← `/brands/hana-travlog/`
- `og/og-brand-hyundai-zero-edition3.png` ← `/brands/hyundai-zero-edition3/`
- `og/og-brand-shinhan-sol-travel-check.png` ← `/brands/shinhan-sol-travel-check/`
- `og/og-brand-kakao-bank.png` ← `/brands/kakao-bank/`
- `og/og-brand-toss-bank.png` ← `/brands/toss-bank/`
- `og/og-brand-kb-kookmin.png` ← `/brands/kb-kookmin/`
- `og/og-brand-shinhan-bank.png` ← `/brands/shinhan-bank/`
- `og/og-brand-hana-bank.png` ← `/brands/hana-bank/`
- `og/og-brand-k-bank.png` ← `/brands/k-bank/`

_생성: 2026-12-22 13:41:05 KST · 실패 0건_
