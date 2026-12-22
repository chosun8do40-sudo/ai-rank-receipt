# 라이브 라우트 지도 — 16페이지 + 페이지별 og:image 16종 HTTP 200 실측 (2026-12-22)

> 이 문서는 배포 후 `scripts/route_check.py` 가 **실제 `curl`** 로 32개 URL(페이지 16 + og:image 16)을 요청해 측정한 결과입니다. 각 행의 시각은 요청을 보낸 시각(KST)이며, 라이브 HTML 은 `dist/` 빌드 산출물과 바이트 단위로 일치합니다.

- **사이트 URL**: https://chosun8do40-sudo.github.io/ai-rank-receipt/
- **실측 시각**: 2026-12-22 14:48:05 KST ~ 2026-12-22 14:48:10 KST (KST) · 도구: `curl -sS -L --max-time 30` · User-Agent `Mozilla/5.0 (compatible; genrank-c15-route-check/1.0)`
- **결과**: 페이지 **16/16 HTTP 200** · 페이지별 `og:image` **16/16 HTTP 200 (1200×630 PNG)**
- **측정 시 main HEAD**: `e31c35faa5e0fd7eef72de5ba82a942c433a92cc` · **gh-pages 배포 커밋**: `31700b0bd69cb43b51b1b60ad8e97c41103e6488`
- 재현: `SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" python3 genrank_c15/app/scripts/route_check.py`

## 1. 페이지 16개 — 라이브 URL · `<title>` · `canonical` · `og:image` · HTTP 200

| # | 라이브 URL | `<title>` | `canonical` | `og:image` URL | HTTP | curl 실측 시각 (KST) | 응답 | SHA-256(앞 12자) |
|---:|---|---|---|---|---:|---|---|---|
| 1 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | AI 오추천 손실액 영수증 — AI 1위 그대로 쓰면 연 185,846원 손해 · 12개월 누적 곡선·갈아타기 손익분기점 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 2026-12-22 14:48:05 KST | 139,257B · 46ms | `3f6e4f0e274d` |
| 2 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | 카드 오추천 손실액 영수증 — 내 월 소비로 AI 1위 vs 1위·손익분기점 검산 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 2026-12-22 14:48:05 KST | 61,435B · 134ms | `d75427126551` |
| 3 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | 예치금 오추천 손실액 영수증 — 내 예치금으로 AI 1위 파킹통장 검산·손익분기점 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 2026-12-22 14:48:05 KST | 57,961B · 121ms | `00cf44357137` |
| 4 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | 근거 데이터 — AI가 1위를 만든 출처와 주간 변동 2026-51→2026-52 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 2026-12-22 14:48:06 KST | 156,089B · 127ms | `b5d7e5817ad3` |
| 5 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | 신한카드 Mr.Life — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 2026-12-22 14:48:06 KST | 18,665B · 131ms | `6c3f200b9926` |
| 6 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | 신한카드 Deep Oil — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 2026-12-22 14:48:07 KST | 18,359B · 122ms | `becf5a2c1e6c` |
| 7 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | 삼성카드 &amp; MILEAGE PLATINUM (스카이패스) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 2026-12-22 14:48:07 KST | 19,427B · 117ms | `85fb5c5f15f2` |
| 8 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | 하나 트래블로그 (트래블로그 신용카드) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 2026-12-22 14:48:07 KST | 20,609B · 127ms | `18eab2124f1a` |
| 9 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | 현대카드 ZERO Edition3 (할인형) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 2026-12-22 14:48:07 KST | 18,379B · 106ms | `5e62274a222b` |
| 10 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | 신한카드 SOL트래블 체크 — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 2026-12-22 14:48:08 KST | 19,779B · 215ms | `bd338148c89c` |
| 11 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | 카카오뱅크 세이프박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 2026-12-22 14:48:08 KST | 17,230B · 138ms | `3183c435f2c1` |
| 12 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | 토스뱅크 토스뱅크 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 2026-12-22 14:48:08 KST | 16,785B · 113ms | `e181cb4853e0` |
| 13 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | KB국민은행 모니모 KB 매일이자 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 2026-12-22 14:48:09 KST | 18,745B · 1122ms | `f6eab6f6c9fa` |
| 14 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | 신한은행 신한 슈퍼SOL 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 2026-12-22 14:48:10 KST | 19,131B · 143ms | `bec6321e9f0c` |
| 15 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | 하나은행 달달 하나 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 2026-12-22 14:48:10 KST | 17,731B · 151ms | `3e72183bf98a` |
| 16 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | 케이뱅크 플러스박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 2026-12-22 14:48:10 KST | 16,804B · 109ms | `df411e4a33ae` |

## 2. 페이지별 고유 `og:image` 16장 — HTTP 200 · 1200×630 PNG 실측

| # | 대응 페이지 | `og:image` URL | HTTP | 크기 | 파일 | curl 실측 시각 (KST) | SHA-256(앞 12자) |
|---:|---|---|---:|---|---:|---|---|
| 1 | `/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 1200×630 | 90,886B | 2026-12-22 14:48:05 KST | `8791ea072169` |
| 2 | `/card/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 1200×630 | 89,171B | 2026-12-22 14:48:05 KST | `dac738ce5180` |
| 3 | `/bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 1200×630 | 88,351B | 2026-12-22 14:48:06 KST | `81f65322e148` |
| 4 | `/bias/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 1200×630 | 93,498B | 2026-12-22 14:48:06 KST | `88928837b6a6` |
| 5 | `/brands/shinhan-mr-life/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 1200×630 | 71,959B | 2026-12-22 14:48:06 KST | `e1d83e44bf72` |
| 6 | `/brands/shinhan-deep-oil/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 1200×630 | 80,222B | 2026-12-22 14:48:07 KST | `5bd0faf9c828` |
| 7 | `/brands/samsung-mileage-platinum/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 1200×630 | 92,920B | 2026-12-22 14:48:07 KST | `8aac365b7c78` |
| 8 | `/brands/hana-travlog/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 1200×630 | 79,828B | 2026-12-22 14:48:07 KST | `c61939f2dafb` |
| 9 | `/brands/hyundai-zero-edition3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 1200×630 | 92,348B | 2026-12-22 14:48:08 KST | `b31da8e738f6` |
| 10 | `/brands/shinhan-sol-travel-check/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 1200×630 | 82,073B | 2026-12-22 14:48:08 KST | `670b586f84de` |
| 11 | `/brands/kakao-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 1200×630 | 69,939B | 2026-12-22 14:48:08 KST | `95630f655827` |
| 12 | `/brands/toss-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 1200×630 | 59,038B | 2026-12-22 14:48:08 KST | `1bb257d82ae5` |
| 13 | `/brands/kb-kookmin/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 1200×630 | 70,919B | 2026-12-22 14:48:10 KST | `a16398856a1f` |
| 14 | `/brands/shinhan-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 1200×630 | 69,278B | 2026-12-22 14:48:10 KST | `a984670f03fa` |
| 15 | `/brands/hana-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 1200×630 | 64,737B | 2026-12-22 14:48:10 KST | `94cd9fca28ed` |
| 16 | `/brands/k-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 1200×630 | 66,988B | 2026-12-22 14:48:10 KST | `f83ba60ac94b` |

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

_생성: 2026-12-22 14:48:11 KST · 실패 0건_
