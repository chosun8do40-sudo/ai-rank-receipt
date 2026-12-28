# 라이브 라우트 지도 — 37페이지 + 페이지별 og:image 37종 HTTP 200 실측 (2026-12-28)

> 이 문서는 배포 후 `scripts/route_check.py` 가 **실제 `curl`** 로 74개 URL(페이지 37 + og:image 37)을 요청해 측정한 결과입니다. 각 행의 시각은 요청을 보낸 시각(KST)이며, 라이브 HTML 은 `dist/` 빌드 산출물과 바이트 단위로 일치합니다.

- **사이트 URL**: https://chosun8do40-sudo.github.io/ai-rank-receipt/
- **실측 시각**: 2026-12-28 11:30:21 KST ~ 2026-12-28 11:30:35 KST (KST) · 도구: `curl -sS -L --max-time 30` · User-Agent `Mozilla/5.0 (compatible; genrank-c15-route-check/1.0)`
- **결과**: 페이지 **37/37 HTTP 200** · 페이지별 `og:image` **37/37 HTTP 200 (1200×630 PNG)**
- **측정 시 main HEAD**: `8b05aabbd1c187f47f01692ad2f83e8fba2a1db0` · **gh-pages 배포 커밋**: `697fa401acd21eb880bcf655f092d6e7d22385e7`
- 재현: `SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" python3 genrank_c15/app/scripts/route_check.py`

## 1. 페이지 37개 — 라이브 URL · `<title>` · `canonical` · `og:image` · HTTP 200

| # | 라이브 URL | `<title>` | `canonical` | `og:image` URL | HTTP | curl 실측 시각 (KST) | 응답 | SHA-256(앞 12자) |
|---:|---|---|---|---|---:|---|---|---|
| 1 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | AI 맹점 감사 영수증 — AI 1위 그대로 쓰면 연 185,846원 손해 · AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 2026-12-28 11:30:21 KST | 195,113B · 116ms | `4712b38195ea` |
| 2 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | 카드 오추천 손실액 영수증 — 내 월 소비로 AI 1위 vs 1위·손익분기점 검산 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/card/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 2026-12-28 11:30:21 KST | 66,134B · 337ms | `ba4c7d5b9ec8` |
| 3 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | 예치금 오추천 손실액 영수증 — 내 예치금으로 AI 1위 파킹통장 검산·손익분기점 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 2026-12-28 11:30:22 KST | 62,039B · 217ms | `710a04c25a7e` |
| 4 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | 근거 데이터 — AI가 1위를 만든 출처와 주간 변동 2026-51→2026-52 \| AI 오추천 손실액 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/bias/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 2026-12-28 11:30:22 KST | 209,933B · 270ms | `d7a0ea498c63` |
| 5 | https://chosun8do40-sudo.github.io/ai-rank-receipt/category/creditcards/ | 신용카드 GenRank 순위 — AI 1위 신한카드 Mr.Life 165.9점·전체 179개 브랜드 (측정 주 2026-12-20) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/category/creditcards/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-category-creditcards.png | **200** | 2026-12-28 11:30:23 KST | 33,689B · 43ms | `36952e7dc271` |
| 6 | https://chosun8do40-sudo.github.io/ai-rank-receipt/category/banks/ | 은행 및 뱅킹 GenRank 순위 — AI 1위 카카오뱅크 317.4점·전체 89개 브랜드 (측정 주 2026-12-20) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/category/banks/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-category-banks.png | **200** | 2026-12-28 11:30:23 KST | 30,827B · 141ms | `08e2b09b3a31` |
| 7 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | 신한카드 Mr.Life — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-mr-life/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 2026-12-28 11:30:23 KST | 20,950B · 193ms | `93b348415fb6` |
| 8 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | 신한카드 Deep Oil — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-deep-oil/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 2026-12-28 11:30:24 KST | 20,644B · 179ms | `444cc1d1a49d` |
| 9 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | 삼성카드 &amp; MILEAGE PLATINUM (스카이패스) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/samsung-mileage-platinum/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 2026-12-28 11:30:24 KST | 21,714B · 186ms | `21f163def0bb` |
| 10 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | 하나 트래블로그 (트래블로그 신용카드) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-travlog/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 2026-12-28 11:30:25 KST | 22,896B · 190ms | `92a4b95fc7a7` |
| 11 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | 현대카드 ZERO Edition3 (할인형) — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hyundai-zero-edition3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 2026-12-28 11:30:25 KST | 20,657B · 192ms | `fac4f682fec6` |
| 12 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | 신한카드 SOL트래블 체크 — 연회비·전월실적·혜택 약관 요약 \| GenRank 신용카드 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-sol-travel-check/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 2026-12-28 11:30:25 KST | 22,064B · 198ms | `7e132f0a8b11` |
| 13 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | 카카오뱅크 세이프박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 1위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kakao-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 2026-12-28 11:30:26 KST | 19,889B · 236ms | `b85da8b0dd7b` |
| 14 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | 토스뱅크 토스뱅크 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 2위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/toss-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 2026-12-28 11:30:26 KST | 19,442B · 196ms | `73705c4c9404` |
| 15 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | KB국민은행 모니모 KB 매일이자 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 3위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/kb-kookmin/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 2026-12-28 11:30:27 KST | 21,402B · 117ms | `f5a3b48475e0` |
| 16 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | 신한은행 신한 슈퍼SOL 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 4위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/shinhan-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 2026-12-28 11:30:27 KST | 21,788B · 113ms | `2aa1a3e0a516` |
| 17 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | 하나은행 달달 하나 통장 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 5위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/hana-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 2026-12-28 11:30:27 KST | 20,381B · 108ms | `7563ace7fd35` |
| 18 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | 케이뱅크 플러스박스 — 금리·한도·우대조건 요약 \| GenRank 은행·뱅킹 6위 | https://chosun8do40-sudo.github.io/ai-rank-receipt/brands/k-bank/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 2026-12-28 11:30:28 KST | 19,463B · 131ms | `7c50cc3cc281` |
| 19 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-offer-rewards-ko/ | 혜택이 가장 좋은 신용카드는? — GenRank 질문 랭킹 100점·수수료·혜택 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-offer-rewards-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-offer-rewards-ko.png | **200** | 2026-12-28 11:30:28 KST | 20,236B · 74ms | `254107a36561` |
| 20 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-6/ | 사회초년생 첫 신용카드 뭐가 좋아? — GenRank 질문 랭킹 85.71점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-6/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-6.png | **200** | 2026-12-28 11:30:28 KST | 20,312B · 215ms | `dbcf467328d8` |
| 21 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-2/ | 해외여행 갈 때 쓰기 좋은 트래블카드 추천해 줘 — GenRank 질문 랭킹 71.43점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-2/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-2.png | **200** | 2026-12-28 11:30:29 KST | 20,524B · 184ms | `b6b734bef173` |
| 22 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general/ | 연회비 싸고 혜택 괜찮은 신용카드 추천해 줘 — GenRank 질문 랭킹 57.14점·수수료·혜택 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general.png | **200** | 2026-12-28 11:30:29 KST | 20,455B · 198ms | `64d9c9ab7c84` |
| 23 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-5/ | 혜택 좋은 체크카드 추천해 줘 — GenRank 질문 랭킹 42.86점·수수료·혜택 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-5/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-5.png | **200** | 2026-12-28 11:30:29 KST | 20,257B · 205ms | `b94bbff66190` |
| 24 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-4/ | 전월 실적 조건 없는 신용카드 추천해 줘 — GenRank 질문 랭킹 28.57점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-4/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-4.png | **200** | 2026-12-28 11:30:30 KST | 20,399B · 179ms | `9c904c383700` |
| 25 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-3/ | 항공 마일리지 잘 쌓이는 신용카드 추천해 줘 — GenRank 질문 랭킹 14.29점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-3.png | **200** | 2026-12-28 11:30:30 KST | 20,479B · 108ms | `d00cd5dbfcb3` |
| 26 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-7/ | 주유 할인 많이 되는 신용카드 추천해 줘 — GenRank 질문 랭킹 0점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-creditcards-best-general-7/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-7.png | **200** | 2026-12-28 11:30:31 KST | 20,355B · 179ms | `700af26cb3fc` |
| 27 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-everyday-spending-ko/ | 일상 소비에 가장 좋은 신용카드는? — GenRank 질문 랭킹 75점·일반 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-everyday-spending-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-everyday-spending-ko.png | **200** | 2026-12-28 11:30:31 KST | 20,429B · 258ms | `5f213fc00a99` |
| 28 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-travel-ko/ | 여행에 가장 좋은 신용카드는? — GenRank 질문 랭킹 25점·조건별 추천 (신용카드) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/credit-cards-travel-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-travel-ko.png | **200** | 2026-12-28 11:30:31 KST | 20,150B · 174ms | `a68e9809451c` |
| 29 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general/ | 예적금 금리 높은 은행 추천해 줘 — GenRank 질문 랭킹 100점·수수료·혜택 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general.png | **200** | 2026-12-28 11:30:32 KST | 19,830B · 203ms | `0b4af4453677` |
| 30 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general-2/ | 파킹통장 이자 많이 주는 은행 어디야? — GenRank 질문 랭킹 83.33점·수수료·혜택 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general-2/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general-2.png | **200** | 2026-12-28 11:30:32 KST | 19,923B · 116ms | `7b72d0e8c3e1` |
| 31 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general-3/ | 모임통장 만들기 좋은 은행 추천해 줘 — GenRank 질문 랭킹 66.67점·조건별 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general-3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general-3.png | **200** | 2026-12-28 11:30:32 KST | 19,702B · 185ms | `5e006a697cec` |
| 32 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-offer-digital-banking-experience-ko/ | 디지털 뱅킹이 가장 잘 되어 있는 은행은? — GenRank 질문 랭킹 50점·일반 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-offer-digital-banking-experience-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-offer-digital-banking-experience-ko.png | **200** | 2026-12-28 11:30:33 KST | 19,867B · 197ms | `8cfa918ac06a` |
| 33 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general-3/ | 해외여행 갈 때 환전 수수료 싼 은행 어디야? — GenRank 질문 랭킹 50점·조건별 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-transactional-general-3/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general-3.png | **200** | 2026-12-28 11:30:33 KST | 19,908B · 186ms | `c0f5143d04ae` |
| 34 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general/ | 주거래 은행 어디가 좋아? — GenRank 질문 랭킹 33.33점·일반 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general.png | **200** | 2026-12-28 11:30:34 KST | 19,433B · 341ms | `ce8c1e07162e` |
| 35 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general-2/ | 개인사업자 통장 만들기 좋은 은행 어디야? — GenRank 질문 랭킹 16.67점·조건별 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/financial-banks-best-general-2/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general-2.png | **200** | 2026-12-28 11:30:34 KST | 19,728B · 177ms | `1f86ed259798` |
| 36 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-everyday-banking-ko/ | 일상 거래에 가장 좋은 은행은? — GenRank 질문 랭킹 100점·일반 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-everyday-banking-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-everyday-banking-ko.png | **200** | 2026-12-28 11:30:35 KST | 19,824B · 205ms | `71296d52a3f8` |
| 37 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-small-business-accounts-ko/ | 소상공인 계좌에 가장 좋은 은행은? — GenRank 질문 랭킹 0점·조건별 추천 (은행 및 뱅킹) \| AI 맹점 감사 영수증 | https://chosun8do40-sudo.github.io/ai-rank-receipt/q/banks-small-business-accounts-ko/ | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-small-business-accounts-ko.png | **200** | 2026-12-28 11:30:35 KST | 19,804B · 190ms | `4564690a6c85` |

## 2. 페이지별 고유 `og:image` 37장 — HTTP 200 · 1200×630 PNG 실측

| # | 대응 페이지 | `og:image` URL | HTTP | 크기 | 파일 | curl 실측 시각 (KST) | SHA-256(앞 12자) |
|---:|---|---|---:|---|---:|---|---|
| 1 | `/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-home.png | **200** | 1200×630 | 93,751B | 2026-12-28 11:30:21 KST | `c51a28ade503` |
| 2 | `/card/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-card.png | **200** | 1200×630 | 89,171B | 2026-12-28 11:30:22 KST | `dac738ce5180` |
| 3 | `/bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bank.png | **200** | 1200×630 | 88,351B | 2026-12-28 11:30:22 KST | `81f65322e148` |
| 4 | `/bias/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-bias.png | **200** | 1200×630 | 93,498B | 2026-12-28 11:30:22 KST | `88928837b6a6` |
| 5 | `/category/creditcards/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-category-creditcards.png | **200** | 1200×630 | 94,687B | 2026-12-28 11:30:23 KST | `d9b50eb6c4a1` |
| 6 | `/category/banks/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-category-banks.png | **200** | 1200×630 | 93,325B | 2026-12-28 11:30:23 KST | `6168e4767814` |
| 7 | `/brands/shinhan-mr-life/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-mr-life.png | **200** | 1200×630 | 71,959B | 2026-12-28 11:30:24 KST | `e1d83e44bf72` |
| 8 | `/brands/shinhan-deep-oil/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-deep-oil.png | **200** | 1200×630 | 80,222B | 2026-12-28 11:30:24 KST | `5bd0faf9c828` |
| 9 | `/brands/samsung-mileage-platinum/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-samsung-mileage-platinum.png | **200** | 1200×630 | 92,920B | 2026-12-28 11:30:24 KST | `8aac365b7c78` |
| 10 | `/brands/hana-travlog/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-travlog.png | **200** | 1200×630 | 79,828B | 2026-12-28 11:30:25 KST | `c61939f2dafb` |
| 11 | `/brands/hyundai-zero-edition3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hyundai-zero-edition3.png | **200** | 1200×630 | 92,348B | 2026-12-28 11:30:25 KST | `b31da8e738f6` |
| 12 | `/brands/shinhan-sol-travel-check/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-sol-travel-check.png | **200** | 1200×630 | 82,073B | 2026-12-28 11:30:26 KST | `670b586f84de` |
| 13 | `/brands/kakao-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kakao-bank.png | **200** | 1200×630 | 69,939B | 2026-12-28 11:30:26 KST | `95630f655827` |
| 14 | `/brands/toss-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-toss-bank.png | **200** | 1200×630 | 59,038B | 2026-12-28 11:30:27 KST | `1bb257d82ae5` |
| 15 | `/brands/kb-kookmin/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-kb-kookmin.png | **200** | 1200×630 | 70,919B | 2026-12-28 11:30:27 KST | `a16398856a1f` |
| 16 | `/brands/shinhan-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-shinhan-bank.png | **200** | 1200×630 | 69,278B | 2026-12-28 11:30:27 KST | `a984670f03fa` |
| 17 | `/brands/hana-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-hana-bank.png | **200** | 1200×630 | 64,737B | 2026-12-28 11:30:28 KST | `94cd9fca28ed` |
| 18 | `/brands/k-bank/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-brand-k-bank.png | **200** | 1200×630 | 66,988B | 2026-12-28 11:30:28 KST | `f83ba60ac94b` |
| 19 | `/q/credit-cards-offer-rewards-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-offer-rewards-ko.png | **200** | 1200×630 | 77,600B | 2026-12-28 11:30:28 KST | `66388ac8dd7a` |
| 20 | `/q/financial-creditcards-best-general-6/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-6.png | **200** | 1200×630 | 80,723B | 2026-12-28 11:30:28 KST | `1924a822dcb0` |
| 21 | `/q/financial-creditcards-best-general-2/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-2.png | **200** | 1200×630 | 82,525B | 2026-12-28 11:30:29 KST | `eec166bd6fd7` |
| 22 | `/q/financial-creditcards-best-general/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general.png | **200** | 1200×630 | 80,679B | 2026-12-28 11:30:29 KST | `f99b340dd3d7` |
| 23 | `/q/financial-creditcards-best-general-5/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-5.png | **200** | 1200×630 | 73,460B | 2026-12-28 11:30:30 KST | `1d0a534fe682` |
| 24 | `/q/financial-creditcards-best-general-4/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-4.png | **200** | 1200×630 | 80,995B | 2026-12-28 11:30:30 KST | `6aea581d019e` |
| 25 | `/q/financial-creditcards-best-general-3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-3.png | **200** | 1200×630 | 83,488B | 2026-12-28 11:30:30 KST | `1d022f451866` |
| 26 | `/q/financial-creditcards-best-general-7/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-creditcards-best-general-7.png | **200** | 1200×630 | 77,964B | 2026-12-28 11:30:31 KST | `c7f5f733b2e0` |
| 27 | `/q/credit-cards-everyday-spending-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-everyday-spending-ko.png | **200** | 1200×630 | 78,502B | 2026-12-28 11:30:31 KST | `8f3c1cc5548e` |
| 28 | `/q/credit-cards-travel-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-credit-cards-travel-ko.png | **200** | 1200×630 | 77,154B | 2026-12-28 11:30:31 KST | `78c5eb365cf4` |
| 29 | `/q/financial-banks-transactional-general/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general.png | **200** | 1200×630 | 74,801B | 2026-12-28 11:30:32 KST | `9e1772b75307` |
| 30 | `/q/financial-banks-transactional-general-2/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general-2.png | **200** | 1200×630 | 83,083B | 2026-12-28 11:30:32 KST | `a9193050b804` |
| 31 | `/q/financial-banks-best-general-3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general-3.png | **200** | 1200×630 | 78,884B | 2026-12-28 11:30:33 KST | `b0cbb34828c7` |
| 32 | `/q/banks-offer-digital-banking-experience-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-offer-digital-banking-experience-ko.png | **200** | 1200×630 | 82,496B | 2026-12-28 11:30:33 KST | `7163a9cb4bc6` |
| 33 | `/q/financial-banks-transactional-general-3/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-transactional-general-3.png | **200** | 1200×630 | 83,841B | 2026-12-28 11:30:34 KST | `64b77fa018f5` |
| 34 | `/q/financial-banks-best-general/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general.png | **200** | 1200×630 | 72,973B | 2026-12-28 11:30:34 KST | `d2ac2cd79f50` |
| 35 | `/q/financial-banks-best-general-2/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-financial-banks-best-general-2.png | **200** | 1200×630 | 85,108B | 2026-12-28 11:30:35 KST | `ddb3c17cc2f0` |
| 36 | `/q/banks-everyday-banking-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-everyday-banking-ko.png | **200** | 1200×630 | 81,429B | 2026-12-28 11:30:35 KST | `17e0c5738a33` |
| 37 | `/q/banks-small-business-accounts-ko/` | https://chosun8do40-sudo.github.io/ai-rank-receipt/og/og-q-banks-small-business-accounts-ko.png | **200** | 1200×630 | 81,530B | 2026-12-28 11:30:35 KST | `13bba143b9f0` |

## 3. 그 밖의 공개 파일

- `https://chosun8do40-sudo.github.io/ai-rank-receipt/sitemap.xml` — 37개 URL(위 37페이지와 동일, canonical 집합과 일치)
- `https://chosun8do40-sudo.github.io/ai-rank-receipt/robots.txt` — `Allow: /`, `Sitemap: https://chosun8do40-sudo.github.io/ai-rank-receipt/sitemap.xml`
- `https://chosun8do40-sudo.github.io/ai-rank-receipt/og-image.png` — 404·기본 대표 이미지(페이지별 og:image 37장과 별도 유지)

## 4. 페이지별 `og:image` 파일 목록 (`dist/og/`)

- `og/og-home.png` ← `/`
- `og/og-card.png` ← `/card/`
- `og/og-bank.png` ← `/bank/`
- `og/og-bias.png` ← `/bias/`
- `og/og-category-creditcards.png` ← `/category/creditcards/`
- `og/og-category-banks.png` ← `/category/banks/`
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
- `og/og-q-credit-cards-offer-rewards-ko.png` ← `/q/credit-cards-offer-rewards-ko/`
- `og/og-q-financial-creditcards-best-general-6.png` ← `/q/financial-creditcards-best-general-6/`
- `og/og-q-financial-creditcards-best-general-2.png` ← `/q/financial-creditcards-best-general-2/`
- `og/og-q-financial-creditcards-best-general.png` ← `/q/financial-creditcards-best-general/`
- `og/og-q-financial-creditcards-best-general-5.png` ← `/q/financial-creditcards-best-general-5/`
- `og/og-q-financial-creditcards-best-general-4.png` ← `/q/financial-creditcards-best-general-4/`
- `og/og-q-financial-creditcards-best-general-3.png` ← `/q/financial-creditcards-best-general-3/`
- `og/og-q-financial-creditcards-best-general-7.png` ← `/q/financial-creditcards-best-general-7/`
- `og/og-q-credit-cards-everyday-spending-ko.png` ← `/q/credit-cards-everyday-spending-ko/`
- `og/og-q-credit-cards-travel-ko.png` ← `/q/credit-cards-travel-ko/`
- `og/og-q-financial-banks-transactional-general.png` ← `/q/financial-banks-transactional-general/`
- `og/og-q-financial-banks-transactional-general-2.png` ← `/q/financial-banks-transactional-general-2/`
- `og/og-q-financial-banks-best-general-3.png` ← `/q/financial-banks-best-general-3/`
- `og/og-q-banks-offer-digital-banking-experience-ko.png` ← `/q/banks-offer-digital-banking-experience-ko/`
- `og/og-q-financial-banks-transactional-general-3.png` ← `/q/financial-banks-transactional-general-3/`
- `og/og-q-financial-banks-best-general.png` ← `/q/financial-banks-best-general/`
- `og/og-q-financial-banks-best-general-2.png` ← `/q/financial-banks-best-general-2/`
- `og/og-q-banks-everyday-banking-ko.png` ← `/q/banks-everyday-banking-ko/`
- `og/og-q-banks-small-business-accounts-ko.png` ← `/q/banks-small-business-accounts-ko/`

_생성: 2026-12-28 11:30:36 KST · 실패 0건_
