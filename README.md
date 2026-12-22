# AI 1위 영수증 — 내 지갑 실전 검증기

GenRank.com 개발·영상 공모전 2027(참가 번호 0368, 개발 트랙) 출품작의 로컬 정적 프로토타입입니다.
GenRank의 AI 추천 순위(측정 주 **2026-12-20**)와 카드·은행 공식 약관 수치를 나란히 놓고,
내 소비·예치금 기준의 실제 손익을 **종이 영수증**처럼 계산해 보여줍니다.

- **신용카드**: 월 소비 항목(공과금·주유·생활/마트·편의점·해외결제·월 총액)을 넣으면 GenRank 신용카드 Top 6의
  예상 연 순혜택(연 혜택 − 연회비)과 AI 1위 대비 차액을 실시간 계산 → `/card/`
- **은행·파킹통장**: 예치금·예치기간·우대조건 충족 여부를 넣으면 은행 Top 6의 세후 실수령 이자(이자소득세 15.4%)와
  AI 1위 대비 차액을 실시간 계산 → `/bank/`
- **AI 출처 신뢰도 영수증**: GenRank `citations` API로 네이버 블로그·카페 인용 vs 공식 금융사 사이트 인용을 비교 → `/`
- **브랜드 12**: 카드 6종 + 은행 6종의 개별 약관 요약·출처·순위 SEO 라우트 → `/brands/{slug}/`

| 구분 | 내용 |
|---|---|
| 기술 스택 | Python 3.12 표준 라이브러리 SSG(`build.py`) + 정적 HTML/CSS/JS (프레임워크·외부 CDN 없음) |
| 배포 산출물 | `dist/` (정적 파일 — Cloudflare Pages / Vercel / GitHub Pages 등 아무 정적 호스팅에 업로드 가능) |
| 페이지 수 | 15 (표지 1 · 카드 1 · 은행 1 · 브랜드 12) + `404.html` |
| 최신 GenRank 측정 주 | `2026-12-20` (전주 `2026-12-13`) |
| 공식 약관 확인일 | `2026-12-22` |
| API 키 | `GENRANK_API_KEY` 환경변수만 사용 — 산출물·저장소·로그에 미포함 |

---

## 1. 이번 측정 주(2026-12-20) 결과 요약

### 신용카드 Top 6 — GenRank `services-financial-creditcards`

| 순위 | 브랜드 | 점수 | 전주 | 공식 약관 핵심 (확인일 2026-12-22) |
|---:|---|---:|---|---|
| 1 | 신한카드 Mr.Life | 165.9 | 1위 | 연회비 15,000/18,000원 · 전월 30만원↑ · 공과금 10%·TIME 10%·주말 마트 10%/주유 60원/L · 월 최대 50,000원 |
| 2 | 신한카드 Deep Oil | 144.5 | 2위 | 연회비 10,000/13,000원 · 전월 30만원↑(주유 제외) · 선택 정유사 주유 10%·차량 10%·생활 5% · 영역별 월 15만/30만원 한도 |
| 3 | 삼성카드 & MILEAGE PLATINUM (스카이패스) | 99.8 | 3위 | 연회비 47,000/49,000원 · 전월실적 없음 · 1,000원당 스카이패스 1마일 + 옵션(해외형/국내형) 2마일(월 2,000마일 한도) |
| 4 | 하나 트래블로그 (트래블로그 신용카드) | 98.6 | 4위 | 연회비 20,000원(체크카드는 0원) · 전월실적 없음 · 국내외 1%·해외 3%(월 5만 하나머니) · 외화 하나머니 결제 시 해외 수수료 면제 |
| 5 | 현대카드 ZERO Edition3 (할인형) | 84.7 | 5위 | 연회비 15,000원 · 전월실적 없음 · 국내외 가맹점 0.8% 청구 할인, 한도 없음 |
| 6 | 신한 SOL트래블 체크 | 83.6 | 7위 | 연회비 0원(체크) · 전월 국내 30만원↑ → 편의점 5%·후불교통 1%·공항 라운지 연 2회(상시) · 해외 수수료 3종 면제(무실적) · 해외 특화 5%·해외 대중교통 1%는 2026-12-31 종료 예정 프로모션 |

### 은행·뱅킹 Top 6 — GenRank `services-financial-banks`

| 순위 | 브랜드 | 점수 | 전주 | 대표 파킹통장 (확인일 2026-12-22) |
|---:|---|---:|---|---|
| 1 | 카카오뱅크 | 317.4 | 2위 ▲1 | **세이프박스** — 연 1.80%(1억원 이하분)/2.70%(초과분) · 보관한도 무제한(2026-12-10 개편) · 우대조건 없음(금리쿠폰 별도) |
| 2 | 토스뱅크 | 312.1 | 1위 ▼1 | **토스뱅크 통장** — 연 1.00% 전액 · 한도·우대조건 없음 (별도 상품 '나눠모으기 통장' 연 1.40%) |
| 3 | KB국민은행 | 228.8 | 3위 | **모니모 KB 매일이자 통장** — 기본 0.10% / 최고 4.00%(200만원 이하·최초 가입 1년 이내, 모니모 앱 전용) — KB Think 2026-05-26 기준 |
| 4 | 신한은행 | 173.1 | 4위 | **신한 슈퍼SOL 통장** — 기본 0.10% / 우대 최고 2.40%p → 최고 2.50%(300만원 이하, 첫 거래 우대 포함 1년 — 공식 상품설명서 2025-01-18 기준; 2차 자료의 200만원·판매종료 표시는 확인 필요) |
| 5 | 하나은행 | 140.5 | 5위 | **달달 하나 통장** — 기본 0.10% / 최고 2.00%(200만원 이하, 급여이체 월 50만원 이상 — 공식 페이지 2026-01-14 기준) |
| 6 | 케이뱅크 | 116.1 | 6위 | **플러스박스** — 연 1.81%(5천만원 이하)/2.50%(초과분) · 우대조건 없음 |

> 기본 시나리오(월 120만원 소비 · 1,000만원 12개월 우대조건 충족)에서
> - 카드: AI 1위 **신한카드 Mr.Life 222,000원** → 이 조건 1위 **신한카드 Deep Oil 407,000원** (차액 +185,000원, 주유 30만원 지출 때문)
> - 은행: AI 1위 **카카오뱅크 152,280원** → 이 조건 1위 **케이뱅크 153,126원** (차액 +846원)
>
> 처럼 AI 1위가 내 조건에서 1위가 아닐 수 있음을 보여줍니다.

### AI 인용 출처 (GenRank citations API, 측정 주 2026-12-20)

| 카테고리 | AI 응답(인용) | 상위 20개 도메인 인용 | 공식 금융사 사이트 | 네이버 블로그·카페 | 최다 인용 도메인 |
|---|---:|---:|---:|---:|---|
| 신용카드 | 48개(46) | 97건 | 10건 (10.3%) — shinhancard.com·card.kbcard.com·bccard.com | 20건 (20.6%) | blog.naver.com 20건 |
| 은행·뱅킹 | 42개(41) | 70건 | 10건 (14.3%) — kakaobank.com·tossbank.com·kbthink.com | 21건 (30.0%) | blog.naver.com 17건 |

GenRank의 `type` 분류에서는 카드사·은행 공식 사이트도 `other`로 묶여 있어, 공식 금융사 도메인은 도메인 이름으로 직접 분류했습니다
(`data/terms_official.json` → `meta.official_domains`).

---

## 2. 폴더 구조

```
genrank_c15/app/
├── README.md                  ← 이 문서
├── .gitignore                 ← .env · 비밀키 차단
├── build.py                   ← 정적 사이트 생성기 (표준 라이브러리만 사용)
├── data/
│   ├── genrank_snapshot.json  ← GenRank API v2 응답 스냅샷 (scripts/fetch_genrank.py 산출)
│   └── terms_official.json    ← 12개 상품 공식 약관 검증표 (+ 계산 파라미터)
├── scripts/
│   ├── fetch_genrank.py       ← GenRank API v2 스냅샷 생성 (GENRANK_API_KEY 환경변수)
│   ├── make_og_image.py       ← og-image.png(1200×630 영수증 스타일) 생성 (PIL)
│   └── calc.py                ← 계산 엔진 Python판 (build.py 기본 시나리오·테스트용)
├── static/
│   ├── style.css              ← 종이 영수증 / 금융 명세서 스타일
│   ├── calculator.js          ← 계산 엔진 JS판 (브라우저·Node 공용)
│   └── og-image.png           ← 대표 이미지
├── tests/
│   ├── test_calculator.py     ← Python↔JS 계산 일치(10+9 시나리오) + 손계산 기대값 검증
│   ├── dom_test.py / dom_runner.js ← dist HTML 인라인 JS를 미니 DOM에서 실행해 DOM 출력 대조
│   ├── site_check.py          ← SEO 메타·내부 링크·필수 문구·금지 요소·API 키 미노출 검사
│   └── preview_capture.py     ← Playwright(Chromium) 로컬 서버 캡처 + 실제 브라우저 계산/레이아웃 점검
└── dist/                      ← 빌드 산출물 (정적 사이트)
    ├── index.html
    ├── card/index.html
    ├── bank/index.html
    ├── brands/{12개 slug}/index.html
    ├── assets/{style.css, calculator.js, favicon.svg}
    ├── og-image.png
    ├── robots.txt · sitemap.xml · .nojekyll · 404.html
```

---

## 3. 로컬 실행 · 빌드

```bash
# 1) (주간 갱신 시) GenRank 스냅샷 다시 받기 — API 키는 환경변수로만 전달
GENRANK_API_KEY="$GENRANK_API_KEY" python3 genrank_c15/app/scripts/fetch_genrank.py

# 2) (선택) og-image.png 재생성 — Pillow 필요
python3 genrank_c15/app/scripts/make_og_image.py

# 3) 정적 사이트 빌드 → dist/
python3 genrank_c15/app/build.py
#   배포 도메인을 바꾸려면: SITE_URL="https://내도메인" python3 genrank_c15/app/build.py

# 4) 로컬 미리보기 (짧게 띄웠다가 종료)
python3 -m http.server 8000 -d genrank_c15/app/dist
#   → http://localhost:8000/ , /card/ , /bank/ , /brands/shinhan-mr-life/
```

`build.py` 는 입력 파일(`data/genrank_snapshot.json`, `data/terms_official.json`, `static/*`)만 읽으며
**네트워크 호출이나 API 키를 전혀 사용하지 않습니다.**
`SITE_URL` 기본값은 `https://genrank-c15.pages.dev` (canonical·OG·sitemap 에 반영).
서브경로 배포(GitHub Pages 프로젝트 페이지)에서는 `SITE_URL=https://<user>.github.io/<repo>` 와 함께 `BASE_PATH=/<repo>` 를 넘깁니다.
내부 링크는 상대경로라 서브경로에서도 그대로 동작하고, `404.html` 의 루트 기준 링크에만 `BASE_PATH` 가 적용됩니다.

### 테스트

```bash
python3 genrank_c15/app/tests/test_calculator.py   # Python↔JS 계산 일치 + 기대값
python3 genrank_c15/app/tests/site_check.py        # SEO·링크·금지 요소·키 미노출
python3 genrank_c15/app/tests/dom_test.py          # dist 인라인 JS를 Node 미니 DOM에서 실행 대조
python3 genrank_c15/app/tests/preview_capture.py   # Playwright 캡처 + 실제 브라우저 검증 (아래 참고)
```

- `preview_capture.py` 는 Chromium(Playwright)이 필요합니다: `python3 -m playwright install chromium`.
  이 작업 환경에서는 `/tmp` 가 128MB tmpfs 라 임시 디렉터리(`TMPDIR`)와 `PLAYWRIGHT_BROWSERS_PATH` 를 워크스페이스 쪽으로 잡아 설치했고,
  Chromium 시스템 라이브러리(`libnspr4`·`libnss3`·`libasound2`·`libatk*`·`libatspi2.0`·`libdbus-1-3`·`libxkbcommon0`·
  `libXcomposite1`·`libXdamage1`·`libXfixes3`·`libXrandr2`·`libXi6`·`libXrender1`)를 우분투 deb 에서 추출해
  `LD_LIBRARY_PATH` 로 넘겨 실행했습니다.
- 캡처 결과: `genrank_c15/preview_home.png`, `preview_card.png`, `preview_bank.png`,
  `preview_brand_card.png`, `preview_brand_bank.png` (+ 모바일 390px: `preview_*_mobile.png`).

---

## 4. 사용한 GenRank API v2 경로

Base URL: `https://www.genrank.com/api/v2` · 인증: `Authorization: Bearer <GENRANK_API_KEY>` · 언어: `ko`

| 용도 | Method · Path | 주요 파라미터 | 스냅샷 위치 |
|---|---|---|---|
| 측정 주 목록 | `GET /runs` | `language=ko` | `runs` |
| 신용카드 순위 (Top 20) | `GET /categories/services-financial-creditcards/rankings` | `language=ko&limit=20` | `categories.services-financial-creditcards.rankings` |
| 신용카드 질문 | `GET /categories/services-financial-creditcards/questions` | `language=ko&limit=20` | `...questions` |
| 신용카드 인용 출처 | `GET /categories/services-financial-creditcards/citations` | `language=ko&limit=20&urls=3` | `...citations` |
| 은행·뱅킹 순위 (Top 20) | `GET /categories/services-financial-banks/rankings` | `language=ko&limit=20` | `categories.services-financial-banks.rankings` |
| 은행·뱅킹 질문 | `GET /categories/services-financial-banks/questions` | `language=ko&limit=20` | `...questions` |
| 은행·뱅킹 인용 출처 | `GET /categories/services-financial-banks/citations` | `language=ko&limit=20&urls=3` | `...citations` |

- `fetch_genrank.py` 는 429/5xx 에 대해 지수 백오프로 재시도(최대 4회)하며, 요청 간 0.4초 간격을 둡니다.
- 스냅샷 메타: `meta.week_start = "2026-12-20"`, `meta.previous_week = "2026-12-13"`, `meta.fetched_at = "2026-12-22T01:58:07+00:00"`.
- GenRank 웹 페이지 링크(출처 표기): 카테고리 `https://www.genrank.com/ko-kr/c/{category_key}` ·
  브랜드 `https://www.genrank.com/ko-kr/e/{url-encoded slug}`.
- **API 키는 어디에도 저장되지 않습니다** — 스냅샷 JSON에는 응답 데이터만 들어갑니다.

---

## 5. 데이터 출처 · 확인일 (공식 약관 검증표)

확인일: **2026-12-22** · 기준 측정 주: **2026-12-20** · 통화: KRW · 세율: 이자소득세+지방소득세 15.4%
(2026-12-22 재확인: 각 상품의 공식 페이지·상품설명서 기준일을 갱신하고, 상품별 `verified_basis`·`caution`(놓치기 쉬운 주의점)을 `terms_official.json`에 추가)

### 신용카드 6종

| 카드 | 연회비(국내/해외) | 전월실적 | 주요 혜택·한도 | 공식 URL | 확인 |
|---|---|---|---|---|---:|
| 신한카드 Mr.Life | 15,000 / 18,000원 | 30만원↑ | 공과금 10%(월 3천/7천/1만) · TIME 10%(1만/2만/3만) · 주말 마트 10%·주유 60원/L(3천/7천/1만, 휘발유·등유·경유만·LPG 제외) · 심의필 2026-07-01 | https://www.shinhancard.com/pconts/html/card/apply/credit/1187937_2207.html | 2026-12-22 |
| 신한카드 Deep Oil | 10,000 / 13,000원 | 30만원↑ (주유·LPG 제외) | 선택 정유사 주유 10% · 차량 10% · 생활 5% (영역별 월 이용금액 15만/30만) · CGV 5천원 월 1~2회 · 심의필 2026-08-07 | https://www.shinhancard.com/pconts/html/card/apply/credit/1188274_2207.html | 2026-12-22 |
| 삼성카드 & MILEAGE PLATINUM (스카이패스) | 47,000 / 49,000원 | 없음 | 기본 1,000원당 1마일(한도 없음) · 해외형(해외 가맹점·직구)/국내형(백화점·주유·커피·편의점·택시) 택1 2마일(월 2,000마일 한도) · 국세·지방세·공과금·대중교통·등록금 제외(택시는 적립) | https://www.samsungcard.com/home/Card/Cardinfo/PGHPPCCCardCardinfoDetails001?click=main_card_popular5&code=AAP1452 | 2026-12-22 |
| 하나 트래블로그 (트래블로그 신용카드) | 20,000 / 20,000원 (체크 0원) | 없음 | 국내외 1.0% · 신용결제 설정 시 해외 3%(통합 월 5만 하나머니)·수수료 1.2% 부과 / 외화 하나머니 설정 시 수수료 1.2% 면제·적립 없음(택1, 발급 시 기본값은 외화 하나머니) · 환율 100% 우대 | https://www.hanacard.co.kr/OPI41000000D.web?CD_PD_SEQ=16787 | 2026-12-22 |
| 현대카드 ZERO Edition3 (할인형) | 15,000 / 15,000원 | 없음 | 국내외 가맹점 0.8% 청구 할인, 한도 없음 (공과금·전기·가스·관리비·4대보험·등록금·상품권·선불 충전·통행료 등 제외) | https://www.hyundaicard.com/cpc/cr/CPCCR0201_01.hc?cardWcd=ZROE3 | 2026-12-22 |
| 신한 SOL트래블 체크 | 0 / 0원 | 국내 30만원↑ | [상시] 해외 수수료 3종 면제 · 편의점 5%(월 3,000) · 후불교통 1%(월 3,000) · 라운지 연 2회 / [프로모션 ~2026-12-31] 해외 특화 가맹점 5%·해외 대중교통 1% | https://www.shinhancard.com/pconts/html/card/travel/travel%5Fcheck.html | 2026-12-22 |

### 은행 파킹통장 6종

| 은행 · 상품 | 기본금리 | 우대/최고금리 | 한도 | 우대조건 | 공식 URL | 확인 |
|---|---|---|---|---|---|---:|
| 카카오뱅크 세이프박스 | 1.80%(≤1억) / 2.70%(>1억) | 금리쿠폰 최대 +5.00%p (월 1회, 최대 100만원·31일) | 보관한도 무제한 | 없음(쿠폰 별도) | https://www.kakaobank.com/products/safeboxes | 2026-12-22 |
| 토스뱅크 통장 | 1.00% | 없음 | 제한 없음 | 없음 | https://www.tossbank.com/product-service/savings/account | 2026-12-22 |
| KB국민은행 모니모 KB 매일이자 통장 | 0.10% | 최고 4.00% (우대 3.90%p) | 200만원 이하 | 모니모 앱 최초 가입 1년 이내 + 자동이체(건당 0.2%p·최대 3건) + 마케팅 동의 (KB Think 2026-05-26 / KB 공시 2025-10-21) | https://kbthink.com/saving-guide/parking-account.html | 2026-12-22 |
| 신한은행 신한 슈퍼SOL 통장 | 0.10% | 우대 2.40%p → 최고 2.50% | 300만원 이하 (공식 PDF 2025-01-18 기준) | 신한카드·증권·라이프(계약상태 정상) 중 1개 1.40%p / 2개 이상 1.90%p + 첫 거래 0.50%p(1년) — 2차 자료는 200만원·판매종료 표시 | https://img.shinhan.com/sbank2016/seol/20240416000000490002LC000030.PDF?1737127235833= | 2026-12-22 |
| 하나은행 달달 하나 통장 | 0.10% | 최고 2.00% (우대 1.90%p) | 200만원 이하 | 급여이체 월 50만원 이상(또는 공적연금 입금 — 4대 연금·보훈·산재연금은 금액 무관) · 공식 페이지 2026-01-14 기준 | https://kebhana.com/cont/mall/mall08/mall0801/mall080103/1497693_115188.jsp | 2026-12-22 |
| 케이뱅크 플러스박스 | 1.81%(≤5천만) / 2.50%(>5천만) | 없음 | 가입금액 제한 없음(1인 10계좌) | 없음 | https://www.kbanknow.com/web/product/deposit/plusbox | 2026-12-22 |

### 확인하지 못했거나 출처가 엇갈리는 항목 (미확인으로 명시)

- **신한 슈퍼SOL 통장 우대이자 적용 구간·가입 가능 여부**: 확인 가능한 최신 공식 상품설명서(2025-01-18 고시, 준법감시인 사전심사필 2025-01-18~2026-01-17)는 **300만원 이하** — 이후 개정 고시본은 찾지 못함.
  2026-11-27 나무위키는 '200만원 이하·판매종료 표시'로 기재하고, 2026-12-13 비교 글도 신한은행 개인 파킹 상품에서 슈퍼SOL을 제외 → **계산은 공식 PDF 300만원 기준**을 유지하고, 200만원 변경·판매종료(20만좌 소진) 여부는 신한 슈퍼SOL 앱에서 확인 필요.
  2026-09-11자로 '올리브영 SOL통장'(최고 4.5%)은 판매 종료됨이 신한은행 공식 블로그에 안내됨.
- **KB 모니모 KB 매일이자 통장**: KB 공식 상품공시(2025-10-21 재판매, 유효 2025-10-21~2027-09-30)와 KB Think(2026-05-26 업데이트, 심의필 2026-05-28~2027-05-27) 모두 최고 4.0%·200만원 이하·우대 3.9%p로 일치.
  다만 2026-12-22 기준 KB 앱 가입 화면의 당일 고시·판매 잔여 한도(102.5만좌)는 별도 확인 필요. (대안 상품 KB마이핏통장: 비상금 이율 연 1.50%, 최대 200만원, 만 18~38세)
- **삼성카드 MILEAGE PLATINUM**: 아멕스 PLATINUM 등급 부가서비스(라운지·발렛 등) 세부 조건은 별도 안내문 확인 필요. 국내형 옵션 업종은 카드사 원문 기준.
- **하나 트래블로그 무료환전 54종 이벤트**: 하나머니 트래블로그 **신용카드** 페이지는 2027-12-31까지로 적었으나, 하나머니 트래블로그 소개·하나카드 모바일 안내는 2026-12-31까지로 표기 → **공식 안내 간 상이**, 정확한 종료일·연장 여부는 하나카드 공지 확인 필요.
  해외 3% 적립은 '신용결제' 설정 시(수수료 1.2% 부과), 수수료 면제는 '외화 하나머니' 설정 시(적립 없음)에만 각각 적용됩니다(발급 시 기본값은 외화 하나머니, 계산은 둘 중 유리한 쪽 자동 선택).
- **신한 SOL트래블 체크**: 해외 특화 가맹점 5%·해외 대중교통 1%는 2026-12-31까지 프로모션(계산에서 제외). 해외 ATM 한도는 공식 FAQ 기준(USD 10,000/일·월). 마스터카드 MTR 캐시백은 가맹점별 기간이 달라 제외.
- **하나은행 달달 하나 통장**: 공식 상품 페이지 우대금리 기준일 2026-01-14(최고 2.00%)·상품공시 유효 2025-08-26~2027-08-25. 변동금리이므로 가입 전 앱 고시 재확인.
- **케이뱅크 플러스박스**: 5천만원 초과분 금리가 2026-12-09 연 2.20%→연 2.50%로 인상됨(2026-11 비교 시 2.20%). 공식 페이지 조회기준일 2026-12-17.

---

## 6. 계산 규칙 요약

### 카드 (`/card/`, `static/calculator.js` · `scripts/calc.py`)

- 입력: 월 총액, 공과금(전기·가스·통신), 주유, 생활/마트, 편의점, 해외결제 (+ 마일리지 1마일 가치, 휘발유 가격)
- 카테고리 합계가 월 총액보다 크면 월 총액을 합계로 자동 조정하고 경고 표시. 나머지는 '기타(식비·교통·온라인쇼핑 등)'.
- **연 순혜택 = 월 혜택 × 12 − 연회비(해외겸용 기준)** · **AI 1위 대비 차액 = 연 순혜택 − GenRank 1위 카드의 연 순혜택**
- 카드별 주요 가정: 공과금 월 1회 납부(Mr.Life 1회 5만원 상한), 주말 할인은 마트·주유 전액 주말 사용 가정,
  유가 1,700원/L 기준 리터당 60원 환산(≈3.53%), 마일리지 1마일=10원(기본값, 조정 가능), Deep Oil의 주유비는 실적에서 제외,
  SOL트래블 체크의 국내 실적은 `월 총액 − 공과금 − 해외결제`, 트래블로그 해외는 '신용결제 3%−수수료 1.2%'와 '외화 하나머니 수수료 1.2% 면제' 중 유리한 쪽 자동 적용.
- 해외 이용수수료는 트래블로그·SOL트래블 체크의 면제분만 반영하고 그 외 카드의 수수료는 계산에서 제외(오른쪽 가정 안내에 명시).
- 긴급할인(현대카드)·신규 회원 연회비 캐시백·프로모션은 제외.

### 은행 (`/bank/`)

- 입력: 예치금, 예치기간(개월), 우대조건 충족(체크박스)
- 예치기간 일수 = round(개월 × 365 ÷ 12) · 금리 구간별로 `원금 구간 × 금리 × 일수 ÷ 365` 를 원 단위로 내림해 합산(단리 일할)
- 이자소득세 = 세전 이자 × 15.4% (내림), **세후 실수령 = 세전 이자 − 세금**
- 우대조건 충족 시: 각 상품의 우대금리 적용 한도까지만 우대금리, 초과분은 기본금리 (KB 200만원, 신한 300만원, 하나 200만원)
- 우대조건이 없는 상품(카카오·토스·케이뱅크)은 토글과 무관하게 동일. 금리쿠폰·이벤트 금리는 제외.
- **AI 1위 대비 차액 = 세후 실수령 − GenRank 1위 은행(카카오뱅크)의 세후 실수령**

---

## 7. 검증 결과 (2026-12-22)

| 테스트 | 명령 | 결과 |
|---|---|---|
| 계산 엔진: Python↔JS 일치(카드 10 + 은행 9 시나리오) + 손계산 기대값 | `tests/test_calculator.py` | 통과 — 기본 카드 6종·은행 6종 기대값 및 200만원/1억원/1.5억원 케이스 확인 |
| 빌드 HTML 인라인 JS 실행 (미니 DOM) | `tests/dom_test.py` | 통과 — 카드 6단계(입력 변경·합계 초과 경고·리셋), 은행 6단계(우대 토글·프리셋·기간·리셋) |
| SEO·링크·금지 요소·키 미노출 | `tests/site_check.py` | 통과 — HTML 16개, 고유 title/description 16, canonical 15 = sitemap 15, 내부 링크 정상, gradient/backdrop-filter 없음, `GENRANK_API_KEY`/`Bearer` 문자열 없음, 홈 히어로 버튼·반전 요약·브랜드 주의점·기준일 및 `terms_official.json`의 `verified_basis`/`caution` 존재 검사 포함 |
| 실제 브라우저(Chromium headless) 캡처 + 상호작용 | `tests/preview_capture.py` | 통과 — 1280px·390px 가로 넘침 0, 콘솔 오류 0, 카드·은행 입력 변경 결과·'이 조건 1위' 태그 표시 확인 |

미리보기 이미지: `genrank_c15/preview_home.png` · `preview_card.png` · `preview_bank.png` ·
`preview_brand_card.png` · `preview_brand_bank.png` · 모바일 `preview_*_mobile.png`

---

## 8. 배포 메모

- **라이브 배포 (GitHub Pages, 2026-12-22)**: <https://chosun8do40-sudo.github.io/ai-rank-receipt/>
  (소스 저장소: <https://github.com/chosun8do40-sudo/ai-rank-receipt> — `main` 소스 + `gh-pages` 정적 산출물)
- **Cloudflare Pages**: 루트 `genrank_c15/app`, Build command `python3 build.py`, Output directory `dist`,
  환경변수 `SITE_URL=https://<project>.pages.dev`
- **Vercel**: Framework "Other", Build command `python3 build.py`, Output directory `dist`, 환경변수 `SITE_URL`
- **GitHub Pages**: `dist/` 를 `gh-pages` 브랜치 루트로 올리고(또는 Pages artifact) `SITE_URL=https://<user>.github.io/<repo> BASE_PATH=/<repo>` 로 다시 빌드합니다. 저장소 Settings → Pages 의 Source 를 `gh-pages` / `/` 로 지정합니다.
  이번 배포 빌드 명령: `SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt" python3 build.py`
- `robots.txt` 는 `Allow: /`, `sitemap.xml` 에 15개 URL, `.nojekyll` 포함(밑줄 폴더 문제 방지)
- 배포 후에는 Search Console 등에 `sitemap.xml` 제출 권장.

---

## 9. AI 도구 활용 내역

- **기획·설계**: 서비스 콘셉트(듀얼 검증·출처 신뢰도 영수증·실행 액션), 정보 구조, 페이지·SEO 설계, 디자인 원칙(영수증/명세서 톤) 수립.
- **조사**: 카드사·은행 공식 상품 페이지·상품설명서·가이드북을 웹 검색/열람으로 대조해 공식 약관 수치를 `data/terms_official.json` 에 정리
  (공식 출처 URL·확인일·미확인 항목 명시).
- **구현**: Python SSG(`build.py`), 계산 엔진(`static/calculator.js` · `scripts/calc.py`), GenRank 스냅샷 생성기(`scripts/fetch_genrank.py`),
  OG 이미지 생성기(`scripts/make_og_image.py`), 테스트 코드, CSS 디자인을 AI 코딩 에이전트(Pickle)가 작성.
- **검증**: 계산 일치 테스트·DOM 실행 테스트·정적 검사·Playwright 브라우저 캡처를 AI 에이전트가 수행하고 결과를 위 표에 기록.
- GenRank API v2 데이터는 참가 등록 시 발급받은 대회용 API 키로 수집했습니다.

---

## 10. 보안

- `GENRANK_API_KEY` 는 `scripts/fetch_genrank.py` 가 실행 시점의 환경변수(`os.environ["GENRANK_API_KEY"]`)로만 읽으며,
  요청 헤더(`Authorization: Bearer …`) 외에는 어디에도 기록하지 않습니다.
- 저장소·정적 산출물에는 키·토큰·`.env` 가 없습니다(`.gitignore` 로 `.env*`, `*.key`, `*.pem` 차단).
- `site_check.py` 가 `dist/` 전체에서 `GENRANK_API_KEY`·`Authorization`·`Bearer `·`api_key` 문자열이 없는지 검사합니다.
