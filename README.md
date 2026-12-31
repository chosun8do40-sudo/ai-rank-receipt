# AI 오추천 손실액 영수증 — AI vs 내 지갑 역전 시뮬레이터

[![첫선 Verified Debut](https://cheotseon.com/expo/verified/entry-my0xjbqt-sdage.svg)](https://cheotseon.com/expo/cert/CS-R1-E0900)

GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작 (**참가 번호 0368** · 작품 `c_15` · 「AI 1위 영수증」의 v13). **AI가 1위라고 추천한 카드·파킹통장을 그대로 1년 쓰면 내 지갑에서 얼마가 빠져나가는지** — 「AI 말대로 1년 쓰기 vs 내 조건 1위로 갈아타기」 **12개월 누적 순이익 곡선(순수 인라인 SVG)** 과 **갈아타기 손익분기점(몇 개월째부터 흑자 전환)** 으로 즉시 계산하는 정적 웹 서비스입니다. GenRank AI 1위를 카드·은행 공식 약관 숫자로 검산하고, AI가 1위를 고를 때 공식 금융사보다 **네이버 블로그·카페를 2.0배/2.1배 더 인용**한 사실(GenRank `citations` API)을 "내 지갑 연 손실액 **+185,846원**"이라는 한 줄 결론으로 묶었습니다.

**v13: 「AI 맹점 감사 영수증」 첫 화면 재설계 + 390×844 모바일 뷰포트 실캡처 + 예외 상태 3종 실캡처 + 카테고리 2·질문 19 개별 페이지.** ① 홈 첫 화면 순서를 **한 줄 결론(h1) → 4개 상황 1클릭 칩(자차 출퇴근 / 해외여행·직구 / 목돈 파킹 / 사회초년생) → AI 말대로 vs 내 조건 1위 손실 원장 → 「AI 맹점 감사 영수증」(AI 1위 적중률 16.7% = 12칸 중 2칸 · AI 맹점 지수 1.17계단 · 토스뱅크 통장 +2.50 과대평가 ↔ 케이뱅크 플러스박스 −3.75 숨은 1위 · 평균 연 손실 82,439원) → 지금 할 일 3단계**로 바꿨습니다. 긴 설명(lede)·조건 요약(`receiptCond`)·주간 트리거 스트립·이번 주 변동 배너·곡선·손익분기 계산기는 아래로 내려 **모바일 390×844 첫 화면에 결론·칩·손실 영수증·감사 결과가 모두 들어옵니다**(데스크톱 `지금 할 일 3단계` 바 top **736px** < 900px · 모바일 h1 bottom 345px · 칩 bottom 518px · 원장 bottom 795px · 감사 영수증 top 805px · 이번 주 변동 배너 top 8097px). ② **390×844 모바일 뷰포트 실캡처** 7장 — `home-fold-desktop.png` · `home-fold-mobile.png` · `mobile-receipt.png` · `state_empty.png` · `state_slow.png` · `state_error.png` · `bias-mobile-fold.png` — 를 `docs/screenshots/` 에 커밋하고 홈 `#design-rules`(`data-screens` 10장 그리드)와 이 README 상단에 임베드했습니다. ③ 예외 상태 3종(`?empty=1` 빈 결과 · `?slow=1` 느린 응답 · `?error=1` API 오류)을 `#states` 표 + 실캡처 3장 + 데모 링크로 노출하고 `#states` 섹션을 인용 추적보다 앞으로 옮겼습니다. ④ **카테고리 2페이지**(`/category/creditcards/` · `/category/banks/` — GenRank 순위 20개 행별 GenRank.com 링크·질문별 페이지 링크)와 **질문 19페이지**(`/q/{slug}/` — 질문 랭킹 점수·유형·AI 모델별 1위 추정)를 추가해 페이지가 16 → **37**(+ 페이지별 og:image 37장, sitemap 37 URL, 74 URL HTTP 200)이 됐습니다.

### v13 모바일 390×844 첫 화면 · 예외 상태 3종 실캡처 (Playwright Chromium 실제 렌더링)

![AI 맹점 감사 영수증 — 홈 첫 화면 모바일 390×844](docs/screenshots/home-fold-mobile.png)

![상황 칩을 눌러 바뀐 손실 영수증 결과 — 모바일 390×844](docs/screenshots/mobile-receipt.png)

![빈 결과 상태 ?empty=1 — 빈 결과 — 월 소비 0원 · 예치금 0원 패널과 기본 시나리오로 채우기 버튼 (모바일 390×844)](docs/screenshots/state_empty.png)

![느린 응답 상태 ?slow=1 — 3초 타임아웃 배너와 다시 시도 버튼 (모바일 390×844)](docs/screenshots/state_slow.png)

![API 오류 상태 ?error=1 — API 오류 — HTTP 503 배너와 다시 시도 버튼 (모바일 390×844)](docs/screenshots/state_error.png)

![근거 데이터 /bias/ 모바일 첫 화면 390×844](docs/screenshots/bias-mobile-fold.png)

![홈 첫 화면 데스크톱 1280×900 — AI 맹점 감사 영수증](docs/screenshots/home-fold-desktop.png)

**v12: 꾸밈 규칙·화면 자료 텍스트화 + 예외 상태 3종(빈 결과 · 느린 응답 · API 오류) + 호출 API 경로 목록 + 상황 4종 미리보기 표.** ① 홈 `#design-rules`(`data-design-rules`) **꾸밈 규칙**(팔레트 4색 HEX·WCAG 16.61:1/9.00:1/7.61:1 · 글꼴 계층 · `border-radius: 0px` · 폭·여백 토큰 · 모바일 390px 배치 · 인쇄)과 **화면 자료**(실제 렌더링 캡처 6장 썸네일 + `docs/screenshots/` 16장 링크)를 첫 HTML 텍스트로 적었고, 첫 화면의 중복 문구(kicker)와 예외 데모 링크를 걷어내고 **모바일 머리글을 101px 한 줄**로 줄였습니다(가로 넘침 0px · 터치 44px 유지, 데스크톱 `지금 할 일 3단계` 바 top **835px** < 900px). ② `#states` **예외 상태 3종 표** — 빈 결과(`?empty=1`, `data-out="scEmpty"`) · 느린 응답(`?slow=1`, 3초 타임아웃 배너 → 3.6초 자동 복구) · API 오류(`?error=1`, `data-out="loadErr"` + `다시 시도`)를 각각 다른 문구·동작으로 안내합니다. ③ 데이터 출처 캡션과 README 상단에 **호출하는 GenRank.com API v2 경로 7개**를 적었습니다. ④ `data-scenario-matrix` **상황 4종 미리보기 표** — 네 상황의 AI 1위 조합·내 조건 1위 조합·연 차이를 빌드 시 미리 계산(185,846 · 11,453 · 113,846 · 18,612원)해 조건을 바꾸면 결과가 바뀌는 것을 첫 HTML에서 확인할 수 있습니다. 중복이던 '목돈 1,000만 원 파킹 대기' 입력을 주유 25만·월 100만으로 분리했습니다(적중률 16.7%·맹점 지수 1.17계단 유지, 평균 연 손실 82,439원 · 합계 329,757원).

- **라이브**: <https://chosun8do40-sudo.github.io/ai-rank-receipt/> · **저장소**: <https://github.com/chosun8do40-sudo/ai-rank-receipt>
- **측정 주** 2026-12-20 (`2026-52` 에디션, 전주 `2026-51`) · **약관 확인일** 2026-12-22 · **빌드 기준일** 2026-12-28(프로모션 **D-3**) · **출처: GenRank.com**
- **페이지 37** (`/`, `/card/`, `/bank/`, `/bias/`, `/category/{2}/`, `/brands/{12}/`, `/q/{19}/`) + 페이지별 `og:image` 37장(1200×630 PNG) + `sitemap.xml` 37 URL
- **새 측정 주 확인**: GenRank API에 2026-12-27 측정 주가 게시됐지만, 12개 상품 공식 약관표(상위 6위) 재검증 전까지 이 빌드는 **2026-12-20 측정 주** 기준을 유지합니다(2026-12-27 주 카드 5위는 공식 약관표에 없는 우리 카드의정석 2 SUPER로 바뀜).


## 빠른 실행 (Quickstart)

저장소의 `genrank_c15/app` 폴더에서 실행합니다(또는 저장소 루트에서 경로를 붙여 실행).

```bash
# 1) GenRank API v2 스냅샷 (API 키는 GENRANK_API_KEY 환경변수로만 — 저장소·화면·로그에 기록 안 함)
GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/fetch_genrank.py
# 2) 정적 사이트 빌드 → dist/ (37페이지 + 페이지별 og:image 37장 1200×630, 네트워크·API 키 불필요)
SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt" python3 build.py
# 3) 계산 엔진 + 정적 검사 (빠른 확인) → 브라우저 실측은 tests/preview_capture.py · scripts/measure_styles.py
python3 tests/test_calculator.py && python3 tests/site_check.py
```

- 전체 테스트: `python3 tests/dom_test.py`(dist 인라인 JS 미니 DOM 실행) · `python3 tests/preview_capture.py`(Playwright Chromium 37페이지×2뷰포트 + 상호작용·인쇄·다운로드) · `python3 scripts/measure_styles.py`(계산 스타일 실측)
- 환경: Python 3.12 표준 라이브러리 + Pillow(og:image) + lxml·Playwright(테스트). 외부 CDN·런타임 프레임워크 없음.

## 사용한 GenRank.com API v2 경로

**호출하는 GenRank.com API v2 경로 — 7개 (`scripts/fetch_genrank.py`가 호출하는 전체 목록, Base `https://www.genrank.com/api/v2`)**

- `GET /api/v2/runs` — 측정 주 목록 (`language=ko`)
- `GET /api/v2/categories/services-financial-creditcards/rankings` — 신용카드 순위 (`language=ko&limit=20`)
- `GET /api/v2/categories/services-financial-creditcards/questions` — 신용카드 질문 (`language=ko&limit=20`)
- `GET /api/v2/categories/services-financial-creditcards/citations` — 신용카드 인용 출처 (`language=ko&limit=20&urls=3`)
- `GET /api/v2/categories/services-financial-banks/rankings` — 은행·뱅킹 순위 (`language=ko&limit=20`)
- `GET /api/v2/categories/services-financial-banks/questions` — 은행·뱅킹 질문 (`language=ko&limit=20`)
- `GET /api/v2/categories/services-financial-banks/citations` — 은행·뱅킹 인용 출처 (`language=ko&limit=20&urls=3`)

> 같은 경로를 `{slug}` 표기로 쓰면 `GET /api/v2/categories/{slug}/rankings` · `GET /api/v2/categories/{slug}/questions` · `GET /api/v2/categories/{slug}/citations` 입니다. 홈 데이터 출처 캡션(`data-api-map` · `api-map-paths`)에도 같은 7개 경로가 그대로 적혀 있습니다.

Base URL `https://www.genrank.com/api/v2` · 인증 `Authorization: Bearer <GENRANK_API_KEY>` — **`GENRANK_API_KEY` 환경변수 전용**(코드·저장소·화면·로그에 미기록) · `language=ko` · 측정 주 **2026-12-20**

| 용도 | Method · Path | 주요 파라미터 | 응답이 쓰이는 곳 | 대응 공개 페이지 (GenRank.com · 측정 주 2026-12-20) |
|---|---|---|---|---|
| 측정 주 목록 | `GET /api/v2/runs` | `language=ko` | 최신 측정 주·전주(2026-51→2026-52), 측정 주 표기 | 전주 에디션 [2026-51 신용카드](https://www.genrank.com/ko-kr/w/2026-51/c/services-financial-creditcards) · [2026-51 은행](https://www.genrank.com/ko-kr/w/2026-51/c/services-financial-banks) |
| 신용카드 순위 | `GET /api/v2/categories/{slug}/rankings` (`slug=services-financial-creditcards`) | `language=ko&limit=20` | 홈·카드 검산 Top 6 순위·점수·전주 순위, 12개월 곡선 입력, 브랜드 12 | [신용카드 카테고리](https://www.genrank.com/ko-kr/c/services-financial-creditcards) · [2026-52 신용카드 에디션](https://www.genrank.com/ko-kr/w/2026-52/c/services-financial-creditcards) · 브랜드 12개 `/ko-kr/e/{slug}` |
| 신용카드 질문 | `GET /api/v2/categories/{slug}/questions` | `language=ko&limit=20` | 홈 'AI가 실제로 받은 질문'·질문별 GenRank 링크, 브랜드 질문 목록 | 질문 8개 `/ko-kr/q/{slug}` — 예: [혜택이 가장 좋은 신용카드는?](https://www.genrank.com/ko-kr/q/credit-cards-offer-rewards-ko) |
| 신용카드 인용 출처 | `GET /api/v2/categories/{slug}/citations` | `language=ko&limit=20&urls=3` | 홈 손실액 영수증의 "왜"(공식 금융사 10.3% vs 네이버 블로그·카페 20.6% = 2.0배), `/bias/` 도메인 40개 전수 표·CSV/JSON | [2026-52 신용카드 에디션](https://www.genrank.com/ko-kr/w/2026-52/c/services-financial-creditcards) (도메인 40행 행별 링크) |
| 은행·뱅킹 순위 | `GET /api/v2/categories/{slug}/rankings` (`slug=services-financial-banks`) | `language=ko&limit=20` | 홈·은행 검산 Top 6, 주간 변화(카카오뱅크 ▲1·토스뱅크 ▼1, 20.7점 스윙), 브랜드 12 | [은행·뱅킹 카테고리](https://www.genrank.com/ko-kr/c/services-financial-banks) · [2026-52 은행 에디션](https://www.genrank.com/ko-kr/w/2026-52/c/services-financial-banks) · 브랜드 6개 `/ko-kr/e/{slug}` |
| 은행·뱅킹 질문 | `GET /api/v2/categories/{slug}/questions` | `language=ko&limit=20` | 홈 질문 목록, `/bias/` 질문 유형 분석·질문 19개(활성 15+은퇴 4) 전수 표 | 질문 7개 `/ko-kr/q/{slug}` — 예: [예적금 금리 높은 은행 추천해 줘](https://www.genrank.com/ko-kr/q/financial-banks-transactional-general) |
| 은행·뱅킹 인용 출처 | `GET /api/v2/categories/{slug}/citations` | `language=ko&limit=20&urls=3` | 홈 손실액 영수증의 "왜"(공식 금융사 14.3% vs 30.0% = 2.1배), `/bias/` 전 도메인 표·CSV/JSON | [2026-52 은행 에디션](https://www.genrank.com/ko-kr/w/2026-52/c/services-financial-banks) (도메인 40행 행별 링크) |

### GenRank API v2 응답 필드 → 화면 지표 매핑 (데이터 출처 분리: API 응답 vs 공식 약관)

`data/genrank_snapshot.json`은 `scripts/fetch_genrank.py`가 GenRank API v2 응답을 그대로 저장한 스냅샷입니다(**API 키 미포함**, 수집 2026-12-22, 측정 주 `week_start` 2026-12-20 / `previous_week` 2026-12-13). 금액 계산 숫자는 별도 공식 약관 확인표 `data/terms_official.json`(확인일 2026-12-22)에서 오며, 두 파일을 합친 것이 화면의 손익·적중률 지표입니다(같은 **데이터 출처 분리** 캡션이 홈 `.receipt` 아래와 `/bias/` 에도 `data-api-map` 으로 표시됩니다).

| 화면의 지표·수치 | 어느 파일·필드에서 오나 | 화면 위치 |
|---|---|---|
| AI 1위·Top 6 순위·점수·전주 순위 | **API v2** `categories[slug].rankings.rankings[].rank·score·previous_rank` (`services-financial-creditcards` 179개 브랜드 / `services-financial-banks` 89개 브랜드, `.rankings.total`) | 홈 `.receipt` AI 1위 행·Top 6·카드/은행 검산·브랜드 12페이지 |
| 측정 주 표기·주간 변동 | **API v2** `.rankings.week_start 2026-12-20` / `.previous_week 2026-12-13` · `runs.runs[].week_start·status·questions_total` · 전주 점수만 `data/prev_week_scores.json`(GenRank 2026-51 공개 에디션) | 홈 최상단 이번 주 변동 배너·영수증 내 조건 주간 변화 한 줄·`/bias/#weekly-change` |
| AI가 실제로 받은 질문 | **API v2** `.questions.questions[].slug·text·rank.score·status` (신용카드 10개·은행 9개 질문 × 6개 모델 = 응답 48·42개) | 홈 'AI가 실제로 받은 질문'·`/bias/` 질문 19개 전수 표·GenRank 질문 링크 |
| AI 인용 편향 (공식 vs 블로그) | **API v2** `.citations.domains[].domain·responses·urls[]` (`answers[].asked·cited_answers`) → 상위 20개 도메인 인용 97건 = 공식 금융사 10건(10.3%) vs 네이버 블로그·카페 20건(20.6%) = **2.0배**; 은행 70건 = 10건(14.3%) vs 21건(30.0%) = **2.1배** | 홈 손실액 영수증 "왜?"·인용 편향 역추적·`/bias/` 도메인 40개 표·출처 신뢰도 영수증·CSV/JSON |
| 연회비·전월실적·할인 한도·기본/우대금리·보관 한도 | **공식 약관** `data/terms_official.json` (`meta.verified_on 2026-12-22`·`meta.tax_rate 0.154`) | 카드 연 순혜택·파킹통장 세후 이자·12개월 누적 곡선·갈아타기 손익분기점 (`scripts/calc.py`) |
| AI 1위 적중률·AI 맹점 지수 | **API v2의 AI 순위 × 공식 약관 재계산 실제 순위** 교차 (`scripts/calc.py ai_audit()`): 4개 프로필 × 3칸 = 12칸 중 2칸(16.7%), AI 순위와 실제 순위 차이의 평균 1.17계단 | 홈 2줄 요약 `#ai-audit`·`/bias/#ai-audit` 4프로필·12상품 갭 표·CSV·Dataset JSON-LD |

**페이지별 SEO 생성 코드 (`build.py`)**: `head()` (build.py **500–537행**)가 페이지마다 고유한 `<title>`(**515행**)·`<meta name="description">`(**516행**)·`<link rel="canonical">`(**518행**)·`<meta property="og:image">`(**524행**)를 생성합니다. 페이지 경로 → 고유 `og:image` 파일 매핑은 `og_image_rel_path()` (**479행**), 페이지별 제목·설명·og 문구는 각 렌더 함수(`render_home` **1616행**·`render_card_page` **3371행**·`render_bank_page` **3797행**·`render_bias_page` **2886행**·`render_brand_page` **4203행**·`render_category_page`·`render_question_page`)가 넘깁니다. 그 결과 **고유 title 38개(37페이지+404) · description 38개 · canonical 37개 · 페이지별 og:image 37장(고유 URL 37개, 1200×630 PNG)** 이며 `sitemap.xml` 37 URL 과 일치합니다 — 37페이지 + 37 `og:image` = **74/74 URL HTTP 200** curl 실측표는 [`docs/route-map.md`](docs/route-map.md) (브랜드 12개 `/brands/{slug}/` + 카테고리 2개 `/category/{creditcards,banks}/` + 질문 19개 `/q/{slug}/` + `/card/` + `/bank/` + `/bias/` + `/`).

## 예외·오류·빈 상태 처리 검증 요약

**예외 상태 3종 — 화면에서 각각 다른 안내** (홈 `#states` 표 · 데모 `?empty=1` / `?slow=1` / `?error=1` · 카드·은행 페이지에도 세 링크):

| 상태 | 언제 | 화면에 보이는 안내 | 이어지는 동작 | 데모 주소 |
|---|---|---|---|---|
| **빈 결과** | 월 소비 0원 · 예치금 0원 | `빈 결과 — 월 소비 0원 · 예치금 0원` 패널(홈 `data-out="scEmpty"` · 카드·은행 `data-out="empty"`: `월 소비가 0원이라 혜택을 계산할 수 없습니다` / `예치금이 0원이라 이자를 계산할 수 없습니다`) | `기본 시나리오로 채우기` 원클릭 복원 | `/?empty=1` · `/card/?empty=1` · `/bank/?empty=1` |
| **느린 응답** | 계산 스크립트 응답 3초 초과 | `느린 응답 — 계산 스크립트 응답이 3초 이상 지연되고 있습니다(3초 타임아웃)…` 배너(`data-out="loadErr"` · `data-out="loadErrMsg"`) | 지연이 끝나면 자동 재계산(`__c15ready=true`)·배너 숨김(`?slow=1`은 3.6초) | `/?slow=1` · `/card/?slow=1` |
| **API 오류** | GenRank API 429·5xx · JSON 파싱 실패 · 스크립트 차단 | `API 오류 — … 계산 데이터를 불러오지 못했습니다 (HTTP 503)` 배너 + `다시 시도`(`data-act="retry"`) | 새로고침 재시도. 빌드 시 `fetch_genrank.py`는 30초 타임아웃·429/5xx 백오프 후 **기존 스냅샷 보존**·종료 코드 1 | `/?error=1` · `/card/?error=1` · `/bank/?error=1` |

- **빈 결과**: 월 소비 0원·예치금 0원 → 안내 패널 + 원클릭 기본값 복원(`data-out="empty"`), 월 30만원 미만 전월실적 안내(`below`), 예치금 1억원 초과 예금자보호 경고(`protect`). **느린 응답**: 스크립트 지연 3초 타임아웃(`setTimeout`) → `느린 응답 — …` 배너. `?slow=1` 데모는 3.6초 뒤 자동으로 다시 계산해 배너를 내립니다. **API 오류**: 차단(`onerror`)·JSON 파싱/계산 예외(`try/catch`)·`?error=1` 데모 → `API 오류 — 계산 데이터를 불러오지 못했습니다` 배너 + `다시 시도`(`loadErr`); `fetch_genrank.py`는 30초 타임아웃·429/5xx 백오프·빈 응답·JSON 오류 시 **기존 스냅샷 보존** 후 종료 코드 1.
- **빈·지연·오류 상태 코드 위치 (`build.py` 행 번호)**: 빈 결과 — 홈 `data-out="scEmpty"` 패널 **1824–1828행** + `data-act="restore-scenario"` 복원 버튼 **1827행**·클릭 처리 **2521–2523행**, `/card/` `data-out="empty"` **3503–3507행**·`data-out="below"` **3508–3512행**·`restoreMsg` **3502행**·**3738–3746행**, `/bank/` `data-out="empty"` **3915–3919행**·`data-out="protect"` **3920–3923행**·`restoreMsg` **3914행**·**4173–4181행**. 느린 응답·API 오류 — `load_error_banner()` **719–723행**, 얼리 가드 `early_guard_script()` **726–754행**(API 오류 데모 문구 **742행**, 느린 응답 타임아웃 문구 **747행**), 홈 `slowMode`/`errorDemo` **2267–2269행**·실행 분기 **2575행**, `/card/` **3572–3574행**·**3755행**, `/bank/` **3983–3985행**·**4190행**, `/bias/` 내보내기 실패 문구 **2599행**·**2622행**·`BIAS_EXPORT_JS` **2589행~**.
- **자동 검증**: `tests/preview_capture.py` Playwright Chromium 37페이지×2뷰포트 — 가로 넘침 **0px**·콘솔 오류 **0건**·모바일 터치 **44px**·`h1` 1개·인쇄 5페이지·CSV/JSON 다운로드 5/5 (도메인·질문·주간·AI 맹점 갭 CSV + JSON) · 홈 `.ics` 다운로드 2/2(`genrank-c15-reminders.ics` · CRLF · VEVENT 2 — 액션 바 버튼·헤더 스트립 버튼) · 저장 조건 비교(localStorage 스냅샷·인라인 diff `저장 조건 대비 −174,393원/년`·새로고침 유지·덮어쓰기·지우기) · `?empty=1`·`?slow=1`·`?error=1` 세 상태 · **390×844 모바일 첫 화면 접힘 실측(h1 bottom 345px·칩 bottom 518px·원장 bottom 795px·감사 영수증 top 805px·이번 주 변동 배너 top 8097px — 844px 안에 결론·칩·손실 영수증·감사 결과)** · `tests/test_calculator.py`·`dom_test.py`·`site_check.py` 통과 (2026-12-28, 전체 표는 아래 7절).
- **예외 데모 링크(실제 동작 검증)**: 빈 결과 <https://chosun8do40-sudo.github.io/ai-rank-receipt/?empty=1> · </ai-rank-receipt/card/?empty=1> · </ai-rank-receipt/bank/?empty=1> (안내 패널 + 원클릭 기본값 복원) · 느린 응답 <https://chosun8do40-sudo.github.io/ai-rank-receipt/?slow=1>·</ai-rank-receipt/card/?slow=1> (3초 타임아웃 배너 `?slow=1 지연 테스트 데모` → 3.6초 뒤 자동 복구) · API 오류 <https://chosun8do40-sudo.github.io/ai-rank-receipt/?error=1>·</ai-rank-receipt/card/?error=1>·</ai-rank-receipt/bank/?error=1> (`API 오류 —` 배너 + `다시 시도`, 계산하지 않음). 세 데모 링크는 홈 영수증 머리말의 `예외 상태 3종 안내 →`(`#states`)와 `예외 상태 3종` 표, 카드·은행 히어로에도 있습니다.

## 이번 주 변동 (2026-51 → 2026-52) & getComputedStyle 실측

**이번 주 변동 배너(영수증 아래 · 예외 상태 3종 안내 다음 — v13에서 첫 화면 밖으로 내림)** — 매주 월요일 새 측정 주마다 1위·프로모션이 바뀌므로 다시 찾아오게 됩니다.

- **은행 1위 역전**: 카카오뱅크 ▲1 (2→1위, 287.3→317.4점) ↔ 토스뱅크 ▼1 (1→2위, 302.7→312.1점) — **1위 격차 20.7점 스윙**
- **카드 6·7위 역전**: 신한 SOL트래블 체크 ▲1 (7→6위, 76.4→83.6점) ↔ 우리 카드의정석 2 SUPER ▼1 (6→7위, 80.4→77.5점)
- **D-3** (빌드 기준일 2026-12-26): `2026-12-31` 종료 예정 프로모션 — 신한카드 SOL트래블 체크 해외 특화 가맹점 5%·해외 대중교통 1%
- **갈아타기 손익분기점(기본 시나리오)**: AI 1위 조합(신한 Mr.Life + 카카오뱅크) **374,280원** vs 내 조건 1위 조합(신한 Deep Oil + 케이뱅크) **560,126원** → **연 +185,846원**, 연회비 차감 직후 +5,000원 → **1개월째부터 흑자 전환**(+20,070원) → 12개월 누적 **+185,846원**
- **v5 홈 영수증 안 주간 변화 한 줄**: `2026-51 → 2026-52 주간 변동: 은행 1위 역전(카카오뱅크 ▲1 / 토스뱅크 ▼1, 20.7점 스윙)으로 이 조건의 비교 기준이 이번 주 갱신됨` · **다시 올 이유**: `매주 월요일 새 측정 주 갱신 · 프로모션 D-3(2026-12-31 종료)`
- **v13 첫 화면 배치 실측(1280×900 · 2026-12-28)**: 머리글 **66px** → 영수증 top **84px** → h1 **156–257px** → 4개 상황 칩 **310–362px** → 손실 원장 **370–566px** → 「AI 맹점 감사 영수증」(`data-ai-audit`, .receipt 내부) **578–724px** → `지금 할 일 3단계 + 알림·비교` 바 top **736px** (< 900px, 첫 화면 안. Playwright `getBoundingClientRect` 실측, `tests/preview_capture.py`가 `bar_top < 900` 자동 검증) → 주간 트리거 스트립 **1092–1136px** → 조건 요약 **1144–1230px** → 이번 주 변동 배너 **4755–4845px** → 모바일 390×844: 머리글 **101px** → 영수증 top **109px** → h1 **216–345px** → 칩 **413–518px** → 원장 **526–795px** → 감사 영수증 **805–1022px** → 지금 할 일 바 **1034–1620px** → 이번 주 변동 배너 **8097–8233px** · 가로 넘침 0px (v12: 835px → v13: 736px, 이번 주 변동 배너를 영수증 아래로 내려 390×844에서도 결론·칩·손실 영수증이 첫 화면에 들어옵니다)
- **v12 꾸밈 규칙·화면 자료 (`#design-rules`)**: 팔레트 4색 HEX·WCAG 명암비(16.61:1 · 9.00:1 · 7.61:1) · 글꼴 계층(h1 44px/800 → 모바일 28px/800 · 본문 16px/1.62) · `border-radius: 0px` · 폭·여백 토큰 · 모바일 390px 배치 · `@media print` · 쓰지 않는 것(그라데이션·그림자·반투명 유리 효과·이모지·색 띠 카드·숫자 박스 격자)을 첫 HTML 텍스트 표로 적고, 실제 렌더링 캡처 10장 썸네일(`assets/shots/*.png`, `loading="lazy"` — v13에서 390×844 모바일 뷰포트 실캡처 6장·예외 상태 3종 3장·모바일 /bias/ 1장으로 갱신)과 `docs/screenshots/` 23장 링크를 붙였습니다. `tests/site_check.py`·`tests/preview_capture.py`가 섹션·표·이미지 로드(자연 크기 > 0)를 검사합니다.
- **v12 예외 상태 3종 (`#states`)**: 빈 결과(`?empty=1`) · 느린 응답(`?slow=1`) · API 오류(`?error=1`)를 각각 다른 문구·요소로 안내하고, 홈 영수증 머리말(`예외 상태 3종 안내 →`)과 카드·은행 히어로에 세 데모 링크를 모두 노출합니다.
- **v12 상황 4종 미리보기 표 (`data-scenario-matrix`)**: 네 상황(자차 출퇴근 185,846 · 해외여행·직구 11,453 · 목돈 파킹 대기 113,846 · 사회초년생 첫 카드 18,612)의 AI 1위 조합·내 조건 1위 조합·연 차이를 빌드 시 미리 계산해 첫 HTML에 실었습니다 — 조건을 바꾸면 결과가 바뀌는 것을 정적 HTML에서 확인할 수 있고, `?scenario=` 링크로 그 상황을 바로 엽니다.
- **v11 GenRank.com 인라인 딥링크**: 홈 데이터 행별 링크 — 원장 4행 GenRank.com(`gr-inline`) · 적중 요약 2줄 토스뱅크 통장/케이뱅크 플러스박스(`gr-name`, `/ko-kr/e/toss-bank`·`/ko-kr/e/k-bank`) · Top 6 점수 12개(`a.score` → `/ko-kr/e/{slug}`) · 브랜드 12개 목록 `class="brand-gr"` 12개 · 기본 시나리오 통합 지갑 2행 · 인용 도메인·최다 도메인 인용 원문. `/bias/#genrank-links` 딥링크 매핑 표 7행 + 브랜드 12개 + 질문 19개(질문별 `/ko-kr/q/{slug}`). `/card/`·`/bank/` 결과 6개 행 순위·점수 인라인 링크. `tests/site_check.py`가 12개 링크 개수·매핑 표 행 7·링크 종류를 대조합니다.
- **v12 AI 1위 적중 성적표 2줄 요약(실측 → v12 문구)**: 1줄 `AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (12칸 중 2칸 = 16.7%) · AI 맹점 지수 1.17계단` · 2줄 `토스뱅크 통장 +2.50 과대평가 · 케이뱅크 플러스박스 −3.75 숨은 1위 · 평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)` → 출처 `GenRank.com` 인라인 링크 · `/bias/#ai-audit` 상세 표 링크 — 모두 `scripts/calc.py` `ai_audit()` 반환값(카드 2/4·파킹통장 0/4·통합 지갑 0/4, 12칸 중 2칸 = 16.7%, 맹점 지수 1.17계단, 평균 82,439원 · 합계 329,757원 · 최대 185,846원)과 문자 단위로 일치하며 `tests/site_check.py`가 대조합니다. v12에서 프로필 3(목돈 파킹 대기)을 월 100만·주유 25만으로 분리해 네 상황이 서로 다른 입력·결과가 되었습니다(평균 연 손실 82,439 → 82,439원, 적중률·맹점 지수는 그대로).

### 모바일(390px) · 데스크톱(1280px) 디자인 실측표 (`getComputedStyle` 실측)

> 실측 일시 **2026-12-28T11:19:03+09:00** · Playwright Chromium headless 160.0.8195.19 · 원본 [`docs/style-measurements.json`](docs/style-measurements.json) · 재현 `python3 scripts/measure_styles.py` · 상세 해설 [`docs/design-notes.md`](docs/design-notes.md). 아래 값은 모두 실제 렌더링된 dist의 계산 스타일입니다(추정·수기 기재 없음).

| 요소 (선택자) | 1280px — font-size / weight / line-height · padding · min-height | 390px — font-size / weight / line-height · padding · min-height | color / background-color | border-radius |
|---|---|---|---|---:|
| 본문 body (`body`) | `16px` / 400 / `25.92px` · pad `0 0 0 0` · min-h `0` | `16px` / 400 / `25.92px` · pad `0 0 0 0` · min-h `0` | `rgb(28, 25, 23)` / `rgb(250, 249, 246)` | 0px |
| 페이지 제목 h1 (`h1`) | `44px` / 800 / `50.16px` · pad `0 0 0 0` · min-h `0` | `28px` / 800 / `31.92px` · pad `0 0 0 0` · min-h `0` | `rgb(28, 25, 23)` / `rgba(0, 0, 0, 0)` | 0px |
| 핵심 결론 영수증 .receipt (`.receipt`) | `16px` / 400 / `25.92px` · pad `34 34 34 34` · min-h `0` | `16px` / 400 / `25.92px` · pad `18 14 18 14` · min-h `0` | `rgb(28, 25, 23)` / `rgb(255, 255, 255)` | 0px |
| 내 조건 요약 줄 .receipt-cond (`.receipt-cond`) | `15px` / 400 / `24.3px` · pad `6 10 6 10` · min-h `0` | `15px` / 400 / `24.3px` · pad `6 10 6 10` · min-h `0` | `rgb(28, 25, 23)` / `rgb(241, 245, 244)` | 0px |
| AI 1위 적중 요약 .audit-slim (`.audit-slim`) | `16px` / 400 / `25.92px` · pad `14 20 14 20` · min-h `0` | `16px` / 400 / `25.92px` · pad `18 14 18 14` · min-h `0` | `rgb(28, 25, 23)` / `rgb(255, 255, 255)` | 0px |
| 주요 버튼 .btn--primary (`.btn--primary`) | `14px` / 700 / `17.5px` · pad `10 14 10 14` · min-h `44` | `14px` / 700 / `17.5px` · pad `10 14 10 14` · min-h `44` | `rgb(250, 249, 246)` / `rgb(19, 78, 74)` | 0px |
| 저장·비교 버튼 .btn--secondary.btn--sm (`[data-act="save-cond"]`) | `14px` / 700 / `17.5px` · pad `10 14 10 14` · min-h `44` | `14px` / 700 / `17.5px` · pad `10 14 10 14` · min-h `44` | `rgb(28, 25, 23)` / `rgb(255, 255, 255)` | 0px |
| 상황 칩 .chip (`.chip--situation`) | `14px` / 700 / `18.2px` · pad `8 12 8 12` · min-h `36` | `14px` / 700 / `18.2px` · pad `6 11 6 11` · min-h `44` | `rgb(250, 249, 246)` / `rgb(19, 78, 74)` | 0px |
| 실행 액션 바 .action-bar--steps (`.action-bar--steps`) | `16px` / 400 / `25.92px` · pad `14 16 14 16` · min-h `0` | `16px` / 400 / `25.92px` · pad `14 16 14 16` · min-h `0` | `rgb(28, 25, 23)` / `rgb(250, 249, 246)` | 0px |
| 데이터 출처 캡션 .api-map (`.api-map`) | `12.5px` / 400 / `19.375px` · pad `10 12 10 12` · min-h `0` | `12px` / 400 / `18.6px` · pad `8 10 8 10` · min-h `0` | `rgb(68, 64, 60)` / `rgb(255, 255, 255)` | 0px |
| 전환 선택 select (`select[data-cur-card]`) | `13.5px` / 400 / `normal` · pad `6 8 6 8` · min-h `44` | `13.5px` / 400 / `normal` · pad `6 8 6 8` · min-h `44` | `rgb(28, 25, 23)` / `rgb(255, 255, 255)` | 0px |
| 숫자 입력 input[type=number] (`input[type="number"]`) | `16px` / 400 / `normal` · pad `3 2 3 2` · min-h `auto` | `16px` / 400 / `normal` · pad `3 2 3 2` · min-h `auto` | `rgb(28, 25, 23)` / `rgba(0, 0, 0, 0)` | 0px |
| 데이터 표 table.data-table (`table.data-table`) | `13px` / 400 / `21.06px` · pad `0 0 0 0` · min-h `0` | `13px` / 400 / `21.06px` · pad `0 0 0 0` · min-h `0` | `rgb(28, 25, 23)` / `rgba(0, 0, 0, 0)` | 0px |

- **팔레트 HEX**: 종이 `#FAF9F6` · 흰 패널 `#FFFFFF` · 잉크 `#1C1917` · 딥포레스트 `#134E4A` · 버건디 `#9F1239` · 뮤트 `#57534E`(그라데이션·그림자·글래스모피즘·이모지 없음 — `site_check.py`가 빌드 산출물에서 금지 문자열·이모지 코드포인트를 검사)
- **WCAG 명암비**: 잉크 `#1C1917` on `#FAF9F6` **16.61:1** · 딥포레스트 `#134E4A` on `#FAF9F6` **9.00:1** · 버건디 `#9F1239` on `#FAF9F6` **7.61:1** · 뮤트 `#57534E` on `#FAF9F6` **7.25:1** — 전부 WCAG AA(4.5:1) 이상, 대부분 AAA(7:1) 이상
- **간격·테두리 토큰**: `--max 1120px`(읽기 단락 860px) · 좌우 패딩 `clamp(16px, 4vw, 40px)`(390px에서 16px) · 영수증 패딩 `34px` → 모바일 `18px 14px` · 섹션 상단 여백 `clamp(40px, 6vw, 68px)` · 원장 행 상하 `9px`+점선 1px · 표 셀 패딩 `7px 6px` · `border-radius: 0px`(각진 종이 영수증 모서리) · 모바일 터치 타깃 최소 높이 **44px**
- **74회 렌더링 감사** (37페이지 × 1280px/390px · 2026-12-28T11:28:26+09:00 · [`docs/design-audit.json`](docs/design-audit.json)): 가로 넘침 최대 **0px / 0px** · 콘솔 오류 **0건** · `h1` 정확히 1개(37/37) · 모바일 터치 최소 **44px** · 인쇄 5페이지 · CSV/JSON 다운로드 5/5 · 홈 `.ics` 다운로드 2/2 · **37페이지(브랜드 12 · 카테고리 2 · 질문 19 포함) + 페이지별 og:image 37장 = 74 URL HTTP 200 실측**
- **화면 캡처 23장 인벤토리(`docs/screenshots/`)**: `home-desktop.png` · `home-mobile.png`(전체 페이지) · **`home-fold-desktop.png`(1280×900 뷰포트)** · **`home-fold-mobile.png`(390×844 뷰포트)** · **`mobile-receipt.png`(칩 전환 후 390×844)** · **`state_empty.png` · `state_slow.png` · `state_error.png`(예외 상태 3종 390×844)** · **`bias-mobile-fold.png`(390×844)** · `receipt-desktop.png` · `receipt-mobile.png`(단일 결론 영수증) · `cond-save-desktop.png`(저장 조건 대비 인라인 diff) · `switch-desktop.png` · `switch-mobile.png`(손익분기 계산기) · `card-desktop.png` · `card-mobile.png` · `bank-desktop.png` · `bank-mobile.png` · `bias-desktop.png` · `bias-mobile.png` · `citation-trace-desktop.png` · `citations-desktop.png` · `questions-desktop.png` — 전부 Playwright Chromium 실캡처(1280px/390px)

---

## 화면 자료 (Playwright Chromium 실제 캡처 · 2026-12-28, 데스크톱 1280×900 · 모바일 390×844)

캡처 스크립트가 **37페이지 × 2뷰포트**를 전수 감사합니다: 가로 넘침 0px · 콘솔 오류 0건 · 터치 영역 44px(모바일) · 이번 주 변동 배너 · AI 오추천 손실액 영수증(첫 화면) · 인라인 SVG 12개월 곡선 · 갈아타기 손익분기점 계산기(지금 쓰는 카드·통장 select 변경 → 손익분기·곡선 갱신) · **영수증 안 지금 할 일 3단계(top < 900px)·입력값 요약 줄·주간 변화 한 줄** · 상황 칩·URL 복원(`scenario`+`curCard`+`curBank`)·체크리스트 저장(카드+파킹통장)·빈 결과 안내·`?empty=1`/`?slow=1` 데모·인쇄 모드 · 홈 적중 요약 초슬림 2줄 · `/bias/` CSV/JSON 다운로드 5종. 실측 표는 [`docs/design-notes.md`](docs/design-notes.md), 원본은 [`docs/design-audit.json`](docs/design-audit.json)에 있습니다.

```bash
python3 genrank_c15/app/tests/preview_capture.py
```

### AI 오추천 손실액 영수증 · 12개월 누적 순이익 곡선 · 갈아타기 손익분기점 (데스크톱 / 모바일)

![AI 오추천 손실액 영수증 데스크톱 1280px — 단일 결론 + 순수 인라인 SVG 12개월 곡선 + 월별 표](docs/screenshots/receipt-desktop.png)

![AI 오추천 손실액 영수증 모바일 390px — 반응형 배치](docs/screenshots/receipt-mobile.png)

![갈아타기 손익분기점 계산기 데스크톱 1280px — 지금 쓰는 카드·통장 선택과 12개월 누적 곡선](docs/screenshots/switch-desktop.png)

![갈아타기 손익분기점 계산기 모바일 390px](docs/screenshots/switch-mobile.png)

![내 조건 저장·비교 — 저장 조건 대비 인라인 diff와 덮어쓰기/지우기, .ics 알림 일정 버튼 (데스크톱 1280px)](docs/screenshots/cond-save-desktop.png)

### 홈 — 첫 화면 단일 결론 영수증 · 지금 할 일 3단계 · 상황 칩 (데스크톱 / 모바일)

![홈 데스크톱 1280px — 첫 화면 단일 결론 영수증과 지금 할 일 3단계](docs/screenshots/home-desktop.png)

![홈 모바일 390px — 반응형 배치](docs/screenshots/home-mobile.png)

### 카드 검산 — 월 소비 입력·AI 순위 갭·실행 액션 (데스크톱 / 모바일)

![카드 검산 데스크톱 1280px](docs/screenshots/card-desktop.png)

![카드 검산 모바일 390px](docs/screenshots/card-mobile.png)

### 은행 검산 — 예치금·우대조건·실행 액션 (데스크톱 / 모바일)

![은행 검산 데스크톱 1280px](docs/screenshots/bank-desktop.png)

![은행 검산 모바일 390px](docs/screenshots/bank-mobile.png)

### 근거 데이터 `/bias/` — AI 인용 편향 역추적 · 주간 변동·출처 (데스크톱 / 모바일)

![근거 데이터 /bias/ 데스크톱 1280px](docs/screenshots/bias-desktop.png)

![근거 데이터 /bias/ 모바일 390px](docs/screenshots/bias-mobile.png)

### AI 인용 편향 역추적 · 출처 신뢰도 영수증 · AI가 실제로 받은 질문 (데스크톱 1280px)

![AI 인용 편향 역추적 — 공식 금융사 vs 네이버 블로그·카페](docs/screenshots/citation-trace-desktop.png)

![AI 출처 신뢰도 영수증 — 도메인별 인용 막대·인용 원문 링크](docs/screenshots/citations-desktop.png)

![AI가 실제로 받은 질문 — GenRank 질문 페이지 링크](docs/screenshots/questions-desktop.png)

---

## 사용한 GenRank.com API v2 경로 (요약)

Base URL `https://www.genrank.com/api/v2` · 인증 `Authorization: Bearer <GENRANK_API_KEY>` (환경변수로만 전달 — 저장소·화면·로그에 기록하지 않음) · 언어 `ko` · 측정 주 **2026-12-20**

| 용도 | Method · Path | 주요 파라미터 | 응답이 쓰이는 곳 |
|---|---|---|---|
| 측정 주 목록 | `GET /api/v2/runs` | `language=ko` | 최신 측정 주·전주(전주 대비 순위 변동), 측정 주 표기 |
| 신용카드 순위 | `GET /api/v2/categories/{slug}/rankings` (`slug=services-financial-creditcards`) | `language=ko&limit=20` | 홈·카드 검산 Top 6 순위·점수·전주 순위, 브랜드 12 페이지 |
| 신용카드 질문 | `GET /api/v2/categories/{slug}/questions` | `language=ko&limit=20` | 홈 'AI가 실제로 받은 질문'·질문별 GenRank 링크, 브랜드 페이지 질문 목록 |
| 신용카드 인용 출처 | `GET /api/v2/categories/{slug}/citations` | `language=ko&limit=20&urls=3` | AI 인용 편향 역추적(공식 금융사 vs 네이버 블로그·카페), `/bias/` 전 도메인 40개 전수 표(공식 여부·인용 수·GenRank 출처 링크), 출처 신뢰도 영수증, 인용 원문 링크, CSV/JSON 내보내기 |
| 은행·뱅킹 순위 | `GET /api/v2/categories/{slug}/rankings` (`slug=services-financial-banks`) | `language=ko&limit=20` | 홈·은행 검산 Top 6, `/bias/` 주간 변화 표(전주 점수는 GenRank 2026-51 공개 에디션 페이지), 브랜드 12 페이지 |
| 은행·뱅킹 질문 | `GET /api/v2/categories/{slug}/questions` | `language=ko&limit=20` | 홈 질문 목록·질문별 GenRank 링크, `/bias/` 질문 유형 분석·랭킹 점수·질문 19개(활성 15+은퇴 4) 전수 표 |
| 은행·뱅킹 인용 출처 | `GET /api/v2/categories/{slug}/citations` | `language=ko&limit=20&urls=3` | AI 인용 편향 역추적·`/bias/` 전 도메인 표·출처 신뢰도 영수증·CSV/JSON |

- 스냅샷 생성: `GENRANK_API_KEY="..." python3 genrank_c15/app/scripts/fetch_genrank.py` → `data/genrank_snapshot.json` (측정 주·전주·응답 원문 저장, 키 미포함).
- 전주 점수 보조 데이터: `data/prev_week_scores.json` — GenRank.com 공개 **2026-51 에디션** 페이지에서 2026-12-22 열람한 카테고리별 상위 8개 순위·점수(출처 URL·방법론 v7.1→v7.2 메모 포함). `/bias/` 주간 변화 표에서 이번 주 스냅샷과 비교합니다.
- 주간 자동 갱신: `.github/workflows/update-genrank.yml` (`schedule: cron '0 2 * * 1'` = 매주 월요일 11:00 KST + `workflow_dispatch`) → `fetch_genrank.py` → `build.py` → 테스트 → 변경 시 `main` 커밋·`gh-pages` 배포. 저장소 Settings → Secrets and variables → Actions 에 `GENRANK_API_KEY` 를 등록하면 켜집니다(키는 코드에 없음). 워크플로 의존성에 `pillow` + `fonts-noto-cjk`(페이지별 og:image용 한글 폰트)를 포함했습니다.
- 화면에 연결한 GenRank.com 개별 페이지 링크 31개(브랜드 12 · 카테고리 2 · 에디션 2 · 질문 15)에 더해 `/bias/`가 도메인 40행 각각에 **2026-52 에디션 출처 링크**와 전주 **2026-51 에디션 링크**를 답니다. 라이브 페이지 37개·`og:image` 37개의 HTTP 200 실측 결과는 [`docs/route-map.md`](docs/route-map.md)에 있습니다.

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

## v2 기능 상세

### 1) 첫 화면 미니 검산기 — 상황 칩 4종 (`/#mini-calc`)

| 칩 | 카드 조건 | 파킹통장 조건 | 이 조건 1위 카드 / 은행 (2026-12-20 기준) | 합산 차액 |
|---|---|---|---|---:|
| 자차 출퇴근 직장인 | 월 120만(주유 30만·공과금 15만·마트 25만·편의점 10만·해외 15만) | 1,000만·12개월·우대 | 신한카드 Deep Oil 407,000원 / 케이뱅크 플러스박스 153,126원 | +185,846원 |
| 해외여행·직구 준비 | 월 100만(해외 50만·공과금 8만·마트 15만·편의점 7만) | 300만·6개월·우대 | 신한카드 Mr.Life 162,000원(AI 1위 유지) / KB국민은행 모니모 KB 매일이자 통장 34,357원 | +11,453원 |
| 목돈 1,000만 원 파킹 대기 | 월 100만(주유 25만·공과금 12만·마트 20만·편의점 8만·해외 10만) | 1,000만·12개월·우대 | 신한카드 Deep Oil 335,000원 / 케이뱅크 플러스박스 153,126원 | +113,846원 |
| 사회초년생 첫 카드 | 월 50만(공과금 6만·마트 12만·편의점 8만·해외 4만) | 100만·12개월·우대 | 신한카드 Mr.Life 162,000원(AI 1위 유지) / KB국민은행 모니모 KB 매일이자 통장 33,840원 | +18,612원 |

- 각 칩은 카드·파킹통장을 함께 계산해 **AI 1위 조합 vs 이 조건 1위 조합**의 합산 연 순이익과 차액, 이유 문장을 갱신합니다(계산 엔진 `Calculator.calcWallet`). 네 칩은 서로 다른 입력이고 결과(185,846 · 11,453 · 113,846 · 18,612원)도 모두 다릅니다 — 홈 `data-scenario-matrix` 상황 4종 미리보기 표에서도 같은 값을 정적으로 확인할 수 있습니다(v12에서 '목돈 파킹 대기'를 월 100만·주유 25만으로 분리).
- 선택한 상황은 URL `?scenario=commute|travel|parking|firstcard` 에 저장되어 새로고침·공유·북마크에도 유지됩니다.

### 2) 내 조건 URL 저장·복원 (쿼리스트링)

| 페이지 | 쿼리 파라미터 | 예시 |
|---|---|---|
| `/card/` | `total` `utility` `fuel` `mart` `convenience` `overseas` `mileValue` `fuelPrice` | `/card/?total=800000&utility=100000&fuel=0&mart=100000&convenience=50000&overseas=400000&mileValue=10&fuelPrice=1700` |
| `/bank/` | `principal` `months` `prefer`(1/0) | `/bank/?principal=2000000&months=12&prefer=0` |
| `/` | `scenario` | `/?scenario=travel` |

- 입력을 바꿀 때마다 `history.replaceState` 로 주소를 갱신하므로 주소창 링크를 그대로 북마크·공유하면 같은 조건으로 다시 열립니다.
- `내 조건 결과 링크 복사` 버튼은 클립보드에 복사하고 `복사됨 — 같은 조건으로 다시 열리는 주소: …` 를 표시합니다(클립보드 API 불가 시 textarea 대체).
- 주소의 값이 범위 밖이면 허용 범위로 보정하고, 읽을 수 없으면 기본값으로 채운 뒤 `읽을 수 없는 값 N개는 기본값으로 채움` 안내를 띄웁니다.

### 3) 전월실적·우대조건 체크리스트 · 비교 영수증 인쇄 · 상태 안내

- **체크리스트**: 이 조건 1위 상품의 전월실적·우대조건을 항목별 체크박스로 확인(`data/terms_official.json` 의 `checklist`), 체크 상태는 `localStorage`(`genrank.c15.checklist.v1`)에 저장되어 다음 방문에도 유지.
- **인쇄 영수증**: `window.print()` + `@media print` — 화면 요소를 숨기고 `AI 1위` vs `이 조건 1위` 를 나란히 놓은 비교 영수증만 출력(조건 요약·금액·차이·순위 갭·측정 주·출처: GenRank.com·약관 확인일·인쇄 시각).
- **빈 결과/조건 미달**: `/card/` 모든 항목 0원 → `월 소비가 0원이라 혜택을 계산할 수 없습니다` + 원클릭 복원 버튼, 월 30만원 미만 → 전월실적 조건 카드 안내. `/bank/` 예치금 0원 → 안내 + 복원, 1억원 초과 → 예금자보호 한도 경고.
- **지연·오류 배너**: 계산 스크립트가 3초 안에 준비되지 않거나(`setTimeout`), 스크립트 로드 실패(`onerror`)·JSON 파싱/계산 예외(`try/catch`)가 나면 `계산 데이터를 불러오지 못했습니다` 배너와 `다시 시도` 버튼을 표시.

### 4) AI 순위 vs 내 조건 실제 순위 갭

- 카드·은행 결과마다 `AI 2위 → 내 조건 1위 · ▲1계단` 처럼 표시(기본 시나리오: Deep Oil ▲1계단, Mr.Life ▼1계단, 케이뱅크 ▲5계단, 카카오뱅크 ▼1계단).
- 홈 Top 6 표·기본 시나리오 검산·브랜드 12 페이지에도 같은 기준의 갭을 표시합니다(`gap = AI순위 − 내조건순위`, 동점이면 AI 순위 우선).

### 5) GenRank.com 개별 페이지 링크

| 화면 | 연결한 GenRank.com 주소 |
|---|---|
| 홈 Top 6 표 | 각 브랜드 `/ko-kr/e/{brand}` + 카테고리 `/ko-kr/c/{category}` |
| 카드·은행 결과 행 | 각 상품 `/ko-kr/e/{brand}` + 카테고리 `/ko-kr/c/{category}` |
| 브랜드 12 페이지 | `/ko-kr/e/{brand}` · 카테고리 · 에디션 `/ko-kr/w/{edition}/c/{category}` · 질문 `/ko-kr/q/{slug}` |
| 출처 영수증(인용 도메인 행) | 도메인 이름·`인용 원문` → citations API의 실제 인용 URL, 카테고리·에디션 페이지, 질문 15개 링크 |
| AI가 실제로 받은 질문 | 질문 15개 각각 `/ko-kr/q/{slug}` |

---

## v3 신설 — AI 인용 편향 역추적 리포트 `/bias/`

| 블록 | 내용 (측정 주 2026-12-20 · GenRank API v2) |
|---|---|
| 핵심 발견 4칸 | 신용카드 **2.0배** · 은행 **2.1배** · 활성 질문 15개 중 **조건별 추천 8개(53.3%)** · 전주 1위 역전 **카카오뱅크 2→1위**(317.4점, +30.1) |
| 인용 배율 비교표 | AI 응답(인용) 48(46)/42(41) · 인용 합계 97건/70건 · 공식 금융사 10건(10.3%)/10건(14.3%) · 네이버 블로그·카페 20건(20.6%)/21건(30.0%) · 최다 `blog.naver.com` 20건/17건 · 공식 도메인 `shinhancard.com`·`card.kbcard.com`·`bccard.com` / `kakaobank.com`·`tossbank.com`·`kbthink.com` · GenRank 2026-52 에디션 출처 링크 |
| 전 도메인 표 | 신용카드 20개 + 은행 20개 = **40행 전수**. 각 행: 순위 · 도메인 · GenRank type · 분류 · **공식 여부** · 인용 응답 · 질문 · 모델 · 대표 인용 원문 링크 · **GenRank.com 2026-52 출처 링크** |
| 질문 전수 분석 | 유형 요약(일반 추천 2 · 조건별 추천 8 · 수수료·혜택 5 · 비교 0) + 활성 15개·은퇴 4개 표(유형 · 질문 링크 `/ko-kr/q/...` · 질문 랭킹 점수 · intent · 측정 주 수 · 첫 측정 주 · 1위 추정 모델) |
| 주간 변화 | 2026-51 → 2026-52 상위 8개 표(순위 · 변동 · 전주 점수 · 이번 주 점수 · 증감 · 역전 여부). 역전 3쌍: 카카오뱅크↔토스뱅크(1위, 1위 격차 20.7점 스윙), 신한 SOL트래블 체크↔우리 카드의정석 2 SUPER(6·7위), 우리은행↔IBK기업은행(7·8위). 방법론 v7.1→v7.2 주의 문구 포함 |
| 내보내기 | `data-export` 버튼 4종 → `genrank-c15-bias-report-2026-12-20.json`(54,459B) · `genrank-c15-citation-domains-2026-12-20.csv`(41행) · `genrank-c15-questions-2026-12-20.csv`(20행) · `genrank-c15-weekly-change-2026-12-20.csv`(17행). CSV는 UTF-8 BOM, Playwright 실제 다운로드 **4/4 성공** |

---

## 2. 폴더 구조

```
genrank_c15/app/
├── README.md                  ← 이 문서 (화면 자료 · v3 실측 요약 · GenRank API 경로 표 · 예외 처리 검증 표)
├── .gitignore                 ← .env · 비밀키 차단
├── .github/workflows/
│   └── update-genrank.yml     ← 주간 자동 갱신 (매주 월요일 11:00 KST + 수동 workflow_dispatch · pillow/fonts-noto-cjk 설치)
├── build.py                   ← 정적 사이트 생성기 (37페이지 + 페이지별 og:image 37장 생성, 데이터 경고 출력)
├── data/
│   ├── genrank_snapshot.json  ← GenRank API v2 응답 스냅샷 (scripts/fetch_genrank.py 산출)
│   ├── prev_week_scores.json  ← 전주(2026-51 에디션) 상위 8개 순위·점수 (GenRank.com 공개 에디션 페이지, 출처 URL 포함)
│   └── terms_official.json    ← 12개 상품 공식 약관 검증표 (+ 계산 파라미터 · checklist · promo)
├── docs/
│   ├── design-notes.md        ← v3·v4·v5 실측 디자인 근거 (WCAG 명암비 · 타이포 · 여백 · getComputedStyle 실측 · 37페이지×2뷰포트 감사 · 인쇄 모드)
│   ├── style-measurements.json/.md ← v5 Playwright getComputedStyle 실측 원본·표 (scripts/measure_styles.py 산출)
│   ├── design-audit.json      ← preview_capture.py 가 남기는 실측 감사 원본 (overflow · console · touch · export · print)
│   ├── route-map.md           ← 37개 라이브 URL · title · canonical · og:image · HTTP 200(curl 실측 시각) 표
│   ├── update-genrank.workflow.yml ← GitHub App workflows 권한 제한 우회용 워크플로 템플릿 (같은 내용)
│   └── screenshots/           ← Playwright Chromium 실제 캡처 (README 상단에 표시)
│       ├── home-desktop.png · home-mobile.png · receipt-desktop.png · receipt-mobile.png · switch-desktop.png · switch-mobile.png
│       ├── card-desktop.png · card-mobile.png
│       ├── bank-desktop.png · bank-mobile.png
│       ├── bias-desktop.png · bias-mobile.png
│       └── citation-trace-desktop.png · citations-desktop.png · questions-desktop.png
├── scripts/
│   ├── fetch_genrank.py       ← GenRank API v2 스냅샷 생성 (GENRANK_API_KEY 환경변수, 타임아웃·오류·빈 응답 처리 · 기존 스냅샷 보존)
│   ├── make_og_image.py       ← 대표 og-image.png + 페이지별 고유 og:image(1200×630) 렌더러 (PIL)
│   ├── measure_styles.py      ← v4 Playwright getComputedStyle 실측 → docs/style-measurements.json/.md
│   └── calc.py                ← 계산 엔진 Python판 (build.py 기본 시나리오·테스트용, 순위 갭 포함)
├── static/
│   ├── style.css              ← 종이 영수증 / 금융 명세서 스타일 (491줄 · 인쇄 · 모바일 44px 터치 · /bias/ 표 스타일)
│   ├── calculator.js          ← 계산 엔진 JS판 (카드·은행·통합 지갑·상황 칩·URL 쿼리·순위 갭)
│   └── og-image.png           ← 404/default 대표 이미지
├── tests/
│   ├── test_calculator.py     ← Python↔JS 계산 일치(10+9 시나리오·상황 칩 4종·통합 지갑·URL 쿼리) + 손계산 기대값
│   ├── dom_test.py / dom_runner.js ← dist 인라인 JS를 미니 DOM에서 실행 (카드 14 · 은행 9 · 홈 5단계)
│   ├── site_check.py          ← SEO·37페이지별 og:image·sitemap 37·/bias/ 콘텐츠·CSV/JSON 데이터·docs·README·워크플로·키/개인정보 미노출
│   └── preview_capture.py     ← 37페이지×2뷰포트 Playwright 감사 + 상호작용·터치 44px·인쇄·/bias/ 다운로드 4종 → design-audit.json
└── dist/                      ← 빌드 산출물 (정적 사이트, 40파일)
    ├── index.html
    ├── card/index.html
    ├── bank/index.html
    ├── bias/index.html                  ← v3 신설 AI 인용 편향 역추적 리포트
    ├── brands/{12개 slug}/index.html
    ├── og/og-{home,card,bank,bias,category-2,brand-12,q-19}.png  ← 페이지별 고유 og:image 37장 (1200×630)
    ├── assets/{style.css, calculator.js, favicon.svg}
    ├── og-image.png
    ├── category/{creditcards,banks}/index.html · q/{19개 slug}/index.html  ← v13 카테고리 2·질문 19 페이지
    ├── robots.txt · sitemap.xml(37 URL) · .nojekyll · 404.html
```

---

## 3. 로컬 실행 · 빌드

```bash
# 1) (주간 갱신 시) GenRank 스냅샷 다시 받기 — API 키는 환경변수로만 전달
GENRANK_API_KEY="$GENRANK_API_KEY" python3 genrank_c15/app/scripts/fetch_genrank.py

# 2) 대표 og-image.png 재생성 (선택) — 페이지별 og:image 37장은 build.py 가 매 빌드마다 자동 생성 — Pillow 필요
python3 genrank_c15/app/scripts/make_og_image.py

# 3) 정적 사이트 빌드 → dist/  (37페이지 + og/og-*.png 37장, GitHub Pages 서브경로 기준)
SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt" \
  python3 genrank_c15/app/build.py
#   배포 도메인을 바꾸려면: SITE_URL="https://내도메인" python3 genrank_c15/app/build.py
#   빌드 끝에 스냅샷 노후·빈 응답·순위 주 불일치·체크리스트 누락 경고([경고])가 stderr 로 나옵니다.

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
# 빌드 산출물(dist)을 배포와 같은 SITE_URL·BASE_PATH 로 검사하려면 두 환경변수를 함께 넘깁니다.
export SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt"
python3 genrank_c15/app/tests/test_calculator.py   # Python↔JS 계산 일치 + 기대값 + 시나리오·URL 쿼리
python3 genrank_c15/app/tests/site_check.py        # SEO·37페이지별 og:image·sitemap 37·/bias/ 콘텐츠·CSV/JSON·docs·README·워크플로·키/개인정보 미노출
python3 genrank_c15/app/tests/dom_test.py          # dist 인라인 JS를 Node 미니 DOM에서 실행 대조 (카드·은행·홈)
python3 genrank_c15/app/tests/preview_capture.py   # 37페이지×2뷰포트 감사 + Playwright 캡처 + 실제 브라우저 검증 (아래 참고)
python3 genrank_c15/app/scripts/measure_styles.py  # getComputedStyle 실측 → docs/style-measurements.json/.md (README 상단 표)
```

- `preview_capture.py` 는 Chromium(Playwright)이 필요합니다: `python3 -m playwright install chromium`.
  이 작업 환경에서는 `/tmp` 가 128MB tmpfs 라 임시 디렉터리(`TMPDIR`)와 `PLAYWRIGHT_BROWSERS_PATH` 를 워크스페이스 쪽으로 잡아 설치했고,
  Chromium 시스템 라이브러리(`libnspr4`·`libnss3`·`libasound2`·`libatk*`·`libatspi2.0`·`libdbus-1-3`·`libxkbcommon0`·
  `libXcomposite1`·`libXdamage1`·`libXfixes3`·`libXrandr2`·`libXi6`·`libXrender1`)를 우분투 deb 에서 추출해
  `LD_LIBRARY_PATH` 로 넘겨 실행했습니다.
- 캡처 결과: `genrank_c15/app/docs/screenshots/` (README 상단 표시 이미지) + 로컬 미리보기 사본 `genrank_c15/preview_*.png`.

---

## 4. 사용한 GenRank API v2 경로 (호출 상세)

Base URL: `https://www.genrank.com/api/v2` · 인증: `Authorization: Bearer <GENRANK_API_KEY>` · 언어: `ko`

| 용도 | Method · Path | 주요 파라미터 | 스냅샷 위치 |
|---|---|---|---|
| 측정 주 목록 | `GET /api/v2/runs` | `language=ko` | `runs` |
| 신용카드 순위 (Top 20) | `GET /api/v2/categories/services-financial-creditcards/rankings` | `language=ko&limit=20` | `categories.services-financial-creditcards.rankings` |
| 신용카드 질문 | `GET /api/v2/categories/services-financial-creditcards/questions` | `language=ko&limit=20` | `...questions` |
| 신용카드 인용 출처 | `GET /api/v2/categories/services-financial-creditcards/citations` | `language=ko&limit=20&urls=3` | `...citations` |
| 은행·뱅킹 순위 (Top 20) | `GET /api/v2/categories/services-financial-banks/rankings` | `language=ko&limit=20` | `categories.services-financial-banks.rankings` |
| 은행·뱅킹 질문 | `GET /api/v2/categories/services-financial-banks/questions` | `language=ko&limit=20` | `...questions` |
| 은행·뱅킹 인용 출처 | `GET /api/v2/categories/services-financial-banks/citations` | `language=ko&limit=20&urls=3` | `...citations` |

- `fetch_genrank.py` 는 429/5xx·네트워크 오류·응답 시간 초과(30초)에 대해 지수 백오프로 재시도(최대 4회)하며, 요청 간 0.4초 간격을 둡니다.
  HTTP 401/403/429 오류, 빈 응답(HTTP 200이지만 본문 없음), JSON 파싱 실패, rankings·questions·citations·runs 가 비어 있는 응답은 `ApiError` 로 알리고 **기존 `data/genrank_snapshot.json` 을 덮어쓰지 않은 채** 종료 코드 1로 끝납니다.
- 스냅샷 메타: `meta.week_start = "2026-12-20"`, `meta.previous_week = "2026-12-13"`, `meta.fetched_at = "2026-12-22T01:58:07+00:00"`.
- GenRank 웹 페이지 링크(출처 표기, 2026-12-22 전수 열림 확인): 카테고리 `https://www.genrank.com/ko-kr/c/{category_key}` ·
  브랜드 `https://www.genrank.com/ko-kr/e/{url-encoded slug}` · 질문 `https://www.genrank.com/ko-kr/q/{question-slug}` ·
  에디션 고정 주소 `https://www.genrank.com/ko-kr/w/{YYYY-WW}/c/{category_key}` (2026-12-20 → `2026-52`).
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

### 공통: 순위 갭 · 통합 지갑

- **순위 갭**: 같은 조건에서 6종을 연 순혜택(은행은 세후 이자) 순으로 다시 세워 `conditionRank` 를 매기고 `gap = AI 순위 − 내 조건 순위` 를 계산합니다(동점이면 AI 순위 우선). 양수는 ▲ 상승, 음수는 ▼ 하락.
- **통합 지갑**: `Calculator.calcWallet(cardInput, bankInput, cards, banks)` = 카드 연 순혜택 + 파킹통장 세후 이자의 합산. AI 1위 조합(각 카테고리 1위) vs 이 조건 1위 조합의 합산 차액을 계산합니다(결합 할인 없음).
- **상황 칩 4종**: `Calculator.SCENARIOS` 와 `build.py` 의 `MINI_SCENARIOS` 를 `test_calculator.py` 가 매번 비교해 서버 렌더(첫 화면)와 브라우저 계산이 같은지 검증합니다.

---

## 7. 검증 결과 (2026-12-28)

### 예외·오류·빈 상태 처리 검증 결과

| 상황 | 화면·코드 처리 | 검증 방법 | 결과 |
|---|---|---|---|
| 카드 월 소비 전 항목 0원 | `월 소비가 0원이라 혜택을 계산할 수 없습니다` 상태 패널 + `기본 시나리오로 채우기` 원클릭 복원 (`data-out="empty"`) | Playwright: 6개 입력 0 → 안내 노출 → 복원 클릭 → 합계 950,000원 | 통과 |
| 월 소비 30만원 미만 | `월 소비가 30만원 미만입니다` 안내(전월실적 카드 할인 0원 계산) (`data-out="below"`) | Playwright: 20만원 입력 → 안내 노출 | 통과 |
| 예치금 0원 | `예치금이 0원이라 이자를 계산할 수 없습니다` + 기본 조건 복원 (`data-out="empty"`) | Playwright: 0 입력 → 안내 → 복원 1,000만원 | 통과 |
| 예치금 1억원 초과 | `예치금이 1억원을 넘습니다` 예금자보호 1억원 경고 (`data-out="protect"`) | Playwright: 1.5억원 입력 → 경고 노출 | 통과 |
| JS 지연(3초 초과) | 인라인 얼리 가드 `setTimeout(3000)` → `계산 데이터를 불러오지 못했습니다` 배너 + `다시 시도` 버튼 | Playwright로 스크립트 응답을 지연시켜 확인 | 통과 |
| JS 차단·로드 실패 | `<script onerror>` → 배너 · JSON 파싱/계산 예외 `try/catch` → `c15Fail` | Playwright `route.abort()` (계산 스크립트 차단) | 통과 — 3초 타임아웃 배너 + 다시 시도 |
| `/bias/` 내보내기 실패·로드 실패 | Blob/URL 예외 catch → `내보내기에 실패했습니다` 상태 문구(`data-out="exportMsg"`) / 데이터 로드 실패 시 얼리 가드 배너 | 코드 + Playwright 실제 다운로드 4/4 | 통과 |
| URL 쿼리에 잘못된 값 | 허용 범위 보정 + `읽을 수 없는 값 N개는 기본값으로 채움` 안내 | Playwright `?total=abc&utility=99999999` → 2개 보정, `utility=1000000` | 통과 |
| `fetch_genrank.py` 타임아웃·HTTP 오류·빈 응답·JSON 오류 | 30초 타임아웃 · 429/5xx 지수 백오프 재시도(최대 4회), `ApiError` 시 종료 코드 1로 **기존 `data/genrank_snapshot.json` 을 덮어쓰지 않고** 종료 | 빈 응답·오류 mock 서버 시험 | 통과 — 기존 스냅샷 보존, 종료 코드 1 |
| 빌드 데이터 이상 | `build.py` 가 스냅샷 노후·빈 citations/questions·측정 주 불일치·체크리스트 누락을 `[경고]`로 stderr 출력(빌드는 중단하지 않고 운영자 확인용) | `build.py` 경고 점검 | 경고 0건 |
| 인쇄 시 영수증 없는 페이지 | `body.has-print-receipt` 일 때만 영수증 전용 출력, `/bias/`·브랜드 페이지는 머리글·바닥글만 숨기고 본문 유지(빈 페이지 방지) | Playwright `emulate_media("print")` 5페이지 | 통과 |
| `?empty=1` 빈 입력 상태 데모 (v5) | 홈: `scEmpty` 패널 + `기본 시나리오로 채우기` / 카드·은행: 모든 입력 0원 + `restoreMsg` `빈 입력 상태 데모(?empty=1)` + 원클릭 복원 | Playwright: `/?empty=1` → 패널·receiptCond `월 0만 · 목돈 0원 · 우대 충족`·복원 / `/card/?empty=1`·`/bank/?empty=1` → 빈 패널·restoreMsg·0원 확인 | 통과 |
| `?slow=1` 지연·오류 배너 데모 (v5) | 3초 타임아웃 얼리 가드가 `?slow=1 지연 테스트 데모` 배너 표시 → 3.6초 뒤 계산 완료(`__c15ready=true`)와 함께 배너 자동 숨김 | Playwright: `/?slow=1`·`/card/?slow=1` — 0.4초 숨김 → 3.3초 배너 문구 → 4.4초 자동 복구·계산 결과 확인 | 통과 |
| `?error=1` API 오류 배너 데모 (v12) | 얼리 가드가 `API 오류 — GenRank API 응답 오류 데모(?error=1): API가 503으로 응답해 계산 데이터를 불러오지 못했습니다.` 배너 + `다시 시도` 표시, 계산하지 않음(`__c15ready=false`) | Playwright: `/?error=1`·`/card/?error=1`·`/bank/?error=1` — 배너 노출·문구 `API 오류`·`다시 시도` 버튼·3초 뒤에도 지연 문구로 덮이지 않음 | 통과 |

### 테스트·정적 검사 결과

| 테스트 | 명령 | 결과 |
|---|---|---|
| 계산 엔진: Python↔JS 일치(카드 10 + 은행 9 시나리오) + 손계산 기대값 + 시나리오 4종 통합 지갑 + URL 쿼리 파싱·생성 | `tests/test_calculator.py` | 통과 — 기본 카드 6종·은행 6종 기대값, 200만원/1억원/1.5억원, 갭(Deep Oil ▲1 · Mr.Life ▼1 · 케이뱅크 ▲5 · 카카오뱅크 ▼1), 잘못된 쿼리값 처리 |
| 빌드 HTML 인라인 JS 실행 (미니 DOM) | `tests/dom_test.py` | 통과 — 카드 14단계(입력·경고·리셋·시나리오·갭 문구·0원 빈 상태·30만원 미만·원클릭 복원), 은행 9단계(우대 토글·프리셋·0원 빈 상태·1.5억 보호 경고), 홈 5단계(상황 칩 4종 → 통합 지갑 값·이유 문장·1위 카드 체크리스트 그룹 일치) |
| SEO·37페이지별 og:image·/bias/ 콘텐츠·CSV/JSON 데이터·docs·README·워크플로·키/개인정보 미노출 | `tests/site_check.py` | 통과 — HTML 38개(페이지 37 + 404), 고유 title/description 38, **canonical 37 = sitemap 37**(`/bias/`·카테고리 2·질문 19 포함), **페이지별 고유 og:image 37장(고유 URL 37 · 1200×630 PNG 실측)**·JSON-LD image, 내부 링크 정상, gradient/backdrop-filter 없음, 홈 미니 검산기·역추적·질문·액션 바·체크리스트·인쇄 영수증·상태 패널·AI 맹점 감사 영수증(.receipt 내부)·첫 화면 순서, 브랜드·카테고리·에디션·질문·인용 원문 GenRank 링크 31종, `/bias/` — 도메인 40행·질문 링크 19개·에디션 링크·내보내기 데이터(JSON domains 40·questions 19 / CSV 41·20·17행·BOM), 카테고리 2페이지(순위 20행 행별 GenRank.com 링크·질문별 페이지 링크)·질문 19페이지(질문 랭킹 점수·AI 모델별 1위 추정), `docs/design-notes.md`·`docs/route-map.md`, README API 경로 표·스크린샷 23장·워크플로, 로컬 작업 경로·전화번호·이메일·이름 미노출 |
| 실제 브라우저(Chromium headless) **37페이지 × 2뷰포트 감사** + 상호작용 | `tests/preview_capture.py` | 통과 — **데스크톱 1280px 37페이지·모바일 390px 37페이지 가로 넘침 최대 0px, 콘솔 오류 0건, 터치 타깃 최소 44px(37페이지 전부)**, 홈 칩 4종 값·이유·URL 일치, 링크 복사(클립보드), 체크리스트 localStorage 유지, 카드·은행 갭·빈 상태·30만원 미만·예금자보호 경고·URL 복원·잘못된 값 안내·인쇄 모드 비교 영수증, `/bias/` CSV/JSON 다운로드 4/4(파일명·BOM·행 수·상태 문구), 결과 원본 `docs/design-audit.json` 갱신 |
| 계산 스크립트 차단 시 오류 배너 | 수동(Playwright `route.abort`) | 통과 — `calculator.js` 차단 후 3초 타임아웃 시 `계산 데이터를 불러오지 못했습니다` 배너 + `다시 시도` 표시 |
| GenRank.com 개별 URL 31개 열림 확인 | 브라우저 요청(2026-12-22) | 31/31 정상 — 브랜드 12 · 카테고리 2 · 에디션 2 · 질문 15 (200·정상 제목) |
| 라이브 16 URL + 페이지별 og:image 16 URL HTTP 200 검증 (v12) | `curl` 실측(2026-12-22, 상세 [`docs/route-map.md`](docs/route-map.md)) | **32/32 HTTP 200** — 콘텐츠 SHA-256까지 기록 |
| `fetch_genrank.py` 오류 처리 | 빈 응답·오류 mock 서버 | 통과 — 빈 응답에서 종료 코드 1, 기존 스냅샷 미덮어쓰기, 오류 메시지 출력 |

| v4 갈아타기 손익분기점(calcSwitch) Python↔JS 일치 · SVG | `tests/test_calculator.py` | 통과 — 5개 경우(기본·여행·삼성/KB·이미 1위·기본금리) 시리즈 13개월 값·손익분기·12개월 차이 일치, 기본 1개월째 흑자·12개월 +185,846원, `switchSvg`/`switch_chart_svg` 인라인 SVG 생성 |
| v4 홈 select 변경 → 손익분기·곡선 갱신 | `tests/preview_capture.py` | 통과 — 기본 1개월/+185,846원 → 삼성/KB +360,678원 → 이미 1위(Deep Oil+K bank) 0원 안내, SVG 폴리라인 2개·흑자 전환 표시, 가로 넘침 0px |
| v4 getComputedStyle 실측 | `scripts/measure_styles.py` | 통과 — `body`·`h1`·`.receipt`·`.btn--primary`·`.chip`·`select`·`input`·`table` 1280/390px 16행 + 3페이지 넘침 0px → `docs/style-measurements.json/.md` |
| v4 홈 미니 DOM | `tests/dom_test.py` | 통과 — 홈 11단계(상황 칩 4종 + select 6회: samsung/KB → 이미 1위 0원 → 기본 복귀), 카드 14·은행 9단계 |
| v5 홈 영수증 내부 지금 할 일 3단계·입력값 요약·주간 변화·예외 데모 | `tests/preview_capture.py` | 통과 — `.receipt` 내부 `data-action-bar="home"` 1개·step-no 1/2/3·바 top **806px(< 900px)**·`receiptCond` `월 120만 · 주유 30만 · 목돈 1,000만 · 우대 충족`·내 조건 주간 변화 한 줄·다시 올 이유 한 줄·공식 링크/이름 갱신·카드+파킹통장 체크리스트 동시 표시·select 변경 `receiptNow` 갱신·URL(`scenario`+`curCard`+`curBank`) 복원·`?empty=1`(홈·카드·은행)·`?slow=1` 3초 배너→3.6초 자동 복구 |
| v5 홈 미니 DOM | `tests/dom_test.py` | 통과 — 홈 11단계에서 `receiptCond`·`receiptNow`·`receiptWhy`·`receiptLoss`·`receiptLossTitle`·`rc*` 8개·`officialName`·`ckTitle`·`visibleGroup`(카드+파킹통장)·`ckCount`(카드 3+통장 3=6 / 여행·첫카드 8)까지 Python 계산과 일치 |
| 라이브 37페이지 + 페이지별 og:image 37장 = 74 URL HTTP 200 재검증 | `scripts/route_check.py` (curl) | **74/74 HTTP 200** — 1200×630 PNG 실측 ([`docs/route-map.md`](docs/route-map.md)) |
| v11 GenRank.com 인라인 딥링크·주간 트리거 스트립·차별점 한 줄 | `tests/site_check.py` · `tests/preview_capture.py` | 통과 — 홈·`/bias/`·`/card/`·`/bank/` 데이터 행별 인라인 링크: 적중 요약 2줄 `a.gr-name`(토스뱅크 통장·케이뱅크 플러스박스) + `GenRank.com`·`신용카드`·`은행` 카테고리 링크, Top 6 점수 `a.score` 12개, 브랜드 12개 `a.brand-gr` 12개, `/bias/#genrank-links` 매핑 표 7행 + 브랜드 12개 `/ko-kr/e/` 링크 + 질문 19개 `/ko-kr/q/` 링크, 주간 변화 표 16행·프로필 표 16개·12개 상품 표 12개 `a.gr-name`·`a.gr-inline` 링크, 카드·은행 결과 6행 `a.rank`·`result-meta a` 링크. 스트립 `data-receipt-strip`(측정 주 2026-12-20 · 다음 갱신 01/04(월) 09:00 KST · 프로모션 D-3 · 2026-12-31 종료 · `알림 .ics 받기` 버튼으로 `genrank-c15-reminders.ics` 다운로드 확인) · `data-diff-line`(통합 지갑 12개월 누적 순이익 곡선·갈아타기 손익분기점 1개월째 흑자 전환·AI 1위 적중 성적표 16.7% (2/12) `ai_audit()` 실측) · 새 `.lede--receipt` 문장 · `bar_top` 859px(<900) · `audit-slim` 높이 125px (v11 시점) |
| v11 계산 스타일 재실측 | `scripts/measure_styles.py` | 통과 — 13요소 × 2뷰포트 = 26행, 넘침 `/`·`/bias/`·`/card/` 1280/390 모두 0px(2026-12-28T11:19:03+09:00) |
| v11 예외 상태 재검증 | `tests/preview_capture.py` Playwright | 통과 — `/?empty=1`·`/card/?empty=1`·`/bank/?empty=1` 빈 입력 패널·원클릭 복원, `/?slow=1`·`/card/?slow=1` 3초 지연 배너 → 3.6초 자동 복구, 콘솔 오류 0건 |
| v12 꾸밈 규칙·화면 자료·예외 상태 3종·상황 4종 미리보기 표·API 경로 목록 | `tests/site_check.py` · `tests/preview_capture.py` | 통과 — 홈 `#design-rules` 꾸밈 규칙 표(팔레트 4색·WCAG·글꼴 계층·border-radius 0px·모바일 390px·인쇄) + `data-screens` 캡처 6장(`assets/shots/*.png` 로드 확인) · `#states` `data-states` 표 3행(`data-state="empty|slow|error"` + `?empty=1`·`?slow=1`·`?error=1` 링크) · 홈·`/card/`·`/bank/` 세 데모 링크 · `data-api-map` `호출하는 GenRank.com API v2 경로 (7개)` 7경로(README 상단 목록과 동일) · `data-scenario-matrix` 4행(185,846 · 11,453 · 113,846 · 18,612원, 모두 다른 값) · `?scenario=` 링크로 상황 전환 확인 · 모바일 머리글 101px · `bar_top` 835px(<900, v12 시점) · `?error=1` 배너·`다시 시도` 확인 |
| v12 계산 스타일 재실측 | `scripts/measure_styles.py` | 통과 — 13요소 × 2뷰포트 = 26행, 넘침 `/`·`/bias/`·`/card/` 1280/390 모두 0px(2026-12-28T11:19:03+09:00) |
| v12 예외 상태 3종 Playwright | `tests/preview_capture.py` | 통과 — `/?empty=1` 빈 결과 패널·원클릭 복원 · `/?slow=1`·`/card/?slow=1` 3초 지연 배너 → 3.6초 자동 복구 · `/?error=1`·`/card/?error=1`·`/bank/?error=1` API 오류 배너 + 다시 시도(계산 안 함) · 콘솔 오류 0건 |
| v13 AI 맹점 감사 영수증 첫 화면 재설계·모바일 390×844 접힘 실측 | `tests/preview_capture.py` | 통과 — `.receipt` 내부 순서 paper-head → h1 → 칩 4개 → 손실 원장 → `[data-ai-audit]` → 지금 할 일 바 → 스트립 → 조건 요약, 데스크톱 `bar_top` **736px(< 900)**, 모바일 390×844에서 h1 bottom 345px · 칩 bottom 518px · 원장 bottom 795px · 감사 영수증 top 805px · 이번 주 변동 배너 top 8097px(첫 화면 밖), `.receipt` 안 `AI 맹점 감사 영수증` 문구·`데이터 출처 분리` 유지 |
| v13 모바일 뷰포트 실캡처·예외 상태 3종 실캡처 | `tests/preview_capture.py` · `tests/site_check.py` | 통과 — `docs/screenshots/home-fold-desktop.png`(1280×900) · `home-fold-mobile.png` · `mobile-receipt.png`(travel 칩 전환 후) · `state_empty.png` · `state_slow.png` · `state_error.png` · `bias-mobile-fold.png`(390×844, 2배율) 캡처, `dist/assets/shots/state-empty|slow|error.png` 3장 + `data-screens` 10장 그리드 자연 크기 > 0 · `loading="lazy"` 확인 |
| v13 카테고리 2·질문 19 개별 페이지 | `tests/site_check.py` · `tests/preview_capture.py` | 통과 — `/category/creditcards/`·`/category/banks/`(순위 20행 행별 GenRank.com 링크·질문별 페이지 링크) · `/q/{slug}/` 19개(질문 랭킹 점수·유형·AI 모델별 1위 추정·이전/다음 질문), 페이지마다 고유 title·description·canonical·og:image(1200×630) · h1 1개, 37페이지 × 2뷰포트 넘침 0px·콘솔 오류 0건·터치 44px |
| v13 계산 스타일 재실측 | `scripts/measure_styles.py` | 통과 — 13요소 × 2뷰포트 = 26행, 넘침 `/`·`/bias/`·`/card/` 1280/390 모두 0px(2026-12-28T11:19:03+09:00) |

미리보기 이미지: `genrank_c15/app/docs/screenshots/` (README 상단 표시) · 로컬 사본 `genrank_c15/preview_home.png` · `preview_card.png` · `preview_bank.png` · `preview_bias.png` · `preview_brand_card.png` · `preview_brand_bank.png` · 모바일 `preview_*_mobile.png`

---

---

## 버전 기록 (v5 ~ v13) — 이전 회차 변경 요약

**v13: 「AI 맹점 감사 영수증」 첫 화면 재설계 + 390×844 모바일 뷰포트 실캡처 + 예외 상태 3종 실캡처 + 카테고리 2·질문 19 개별 페이지.** 홈 첫 화면을 한 줄 결론(h1) → 4개 상황 칩 → 손실 원장 → AI 맹점 감사 영수증 → 지금 할 일 3단계 순으로 재배열하고 lede·조건 요약·스트립·이번 주 변동 배너·곡선·손익분기 계산기를 아래로 내렸습니다(데스크톱 bar top 736px, 모바일 390×844 첫 화면에 결론·칩·원장·감사 결과). 예외 상태 3종 실캡처(state_empty/slow/error.png)를 `#states`·README에 임베드, 모바일 뷰포트 캡처 7장을 docs/screenshots·assets/shots에 추가, `/category/{creditcards,banks}/` 2페이지와 `/q/{slug}/` 19페이지를 새로 만들어 페이지 37개(+og:image 37장)로 확장했습니다. 첫 화면·내용·API 키 처리·측정 주 표기는 그대로 유지합니다(새 측정 주 2026-12-27은 공식 약관표 재검증 전이라 2026-12-20 기준 유지, README 상단에 명시).

**v11: 데이터 옆 GenRank.com 인라인 딥링크 + 주간 트리거 스트립 + 여는 순간 문구.** ① 홈·`/bias/`·`/card/`·`/bank/`의 모든 데이터 행에 해당 GenRank.com 페이지로 바로 누를 수 있는 링크를 붙였습니다 — 영수증 원장 4행 GenRank.com 링크, 적중 요약 2줄의 토스뱅크 통장·케이뱅크 플러스박스 브랜드 링크(`class="gr-name"`), Top 6 점수 링크(`class="score"`), 브랜드 12개 목록 행별 `GenRank.com` 링크(`class="brand-gr"`), 카드·은행 결과 행의 순위·GenRank 점수 링크, `/bias/` 프로필·12개 상품·주간 변화 표 행별 링크, `/bias/#genrank-links`의 **GenRank.com 딥링크 매핑 표**(`data-genrank-links` — API v2 엔드포인트 ↔ 공개 페이지 7행 + 브랜드 12개 `/ko-kr/e/{slug}` + 질문 `/ko-kr/q/{slug}`). ② 신규 카드·파킹통장 발급 직전 밤을 여는 순간으로 박은 `.lede--receipt` 한 문장(`신규 카드·파킹통장을 발급받기 직전 밤, AI 1위 조합과 내 조건 1위의 12개월 통합 손익·갈아타기 시점을 영수증 한 장으로 확인하세요`)과 영수증 헤더 바로 위 주간 트리거 스트립(`data-receipt-strip`: 측정 주 2026-12-20 · 다음 갱신 01/04(월) 09:00 KST · 프로모션 D-3 · 2026-12-31 종료 · `알림 .ics 받기` 버튼 `data-act="download-ics-top"`). ③ 영수증 아래 차별점 한 줄(`data-diff-line`): 단일 카드 계산기와 다른 점 — 카드+파킹통장 통합 지갑 12개월 누적 순이익 곡선 · 갈아타기 손익분기점(1개월째 흑자 전환) · AI 1위 적중 성적표 16.7% (2/12) `ai_audit()` 실측. 적중 요약 2줄은 `토스뱅크 통장 +2.50 과대평가 · 케이뱅크 플러스박스 −3.75 숨은 1위 · 평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)`. 빌드 기준일 2026-12-24(프로모션 **D-3**), 1280×900 첫 화면 실측: 영수증 top **174px** → 스트립 bottom 290px → h1 bottom **575px** → 원장 bottom **845px** → 지금 할 일 3단계 바 top **859px** (< 900px).

**v10: 단일 결론 영수증 구조 + AI 1위 적중 성적표 실측 확장.** 홈은 별도 진입 화면 없이 **단일 결론 영수증(`.receipt`)으로 바로 시작**합니다 — 카드·파킹통장을 새로 고르기 직전 1초 만에 확인하는 여는 순간 문장(`카드·파킹통장을 새로 고르기 직전, AI 1위 조합을 그대로 썼을 때 1년에 얼마 손해인지 1초 만에 영수증으로 확인하세요`) → 결론 금액(`+185,846원`) → `지금 할 일 3단계` 실행 액션 바(top **820px** < 900px). 영수증 바로 아래 `AI 1위 적중 성적표` 초슬림 2줄 요약은 `scripts/calc.py ai_audit()` 실측값 그대로 **AI 1위 적중률 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (12칸 중 2칸 = 16.7%)**, **AI 맹점 지수 1.17계단**, **과대평가 1위 토스뱅크 통장(+2.50) · 저평가 숨은 1위 케이뱅크 플러스박스(−3.75)**, **4개 프로필 평균 연 손실 82,439원 (합계 329,757원 · 최대 185,846원)**을 출처 GenRank.com 인라인 링크·`/bias/#ai-audit` 상세 표 링크와 함께 적고, 모바일(390px)·데스크톱(1280px) 계산 스타일 실측표를 13요소 × 2뷰포트 = **26행**으로 갱신했습니다.

**v8: 디자인 근거 실측표 + 두 가지 실제 액션(알림·비교) + API 응답 필드 매핑.** ① 스크린샷을 열기 어려운 환경에서도 레이아웃·색상·여백·글꼴 수치를 바로 확인할 수 있도록 **모바일(390px)·데스크톱(1280px) 디자인 실측표**(계산 스타일 실측값·팔레트 HEX·WCAG 명암비·터치 44px·32회 렌더링 가로 넘침 0px·`docs/screenshots/` 16장 목록)를 이 문서 상단·[`docs/design-notes.md`](docs/design-notes.md)·제품 소개에 함께 적었습니다. ② `지금 할 일 3단계` 바에 **`내 조건 저장·비교`**(localStorage 스냅샷 → 조건을 바꾸거나 다시 열면 `저장 조건 대비 −174,393원/년`처럼 인라인 diff + 덮어쓰기/지우기)와 **`알림 일정(.ics) 내려받기`**(프로모션 종료 `2026-12-31` + 매주 월요일 09:00 GenRank 새 측정 주 점검, RFC 5545 CRLF·75바이트 줄 접기)를 추가했습니다. ③ `.receipt` 원장 행 4곳에 각 상품의 **GenRank.com 개별 링크를 인라인**으로 넣고, `data/genrank_snapshot.json`의 API v2 필드(`rankings`·`questions`·`citations`·`week_start`)와 `data/terms_official.json`(확인일 2026-12-22)을 분리한 **데이터 출처 캡션**(홈 + `/bias/`)을 넣었습니다. 프로모션 D-day는 빌드 기준일 2026-12-23으로 **D-8**.

**v5: 홈 첫 화면은 히어로 문단이 아니라 단일 결론 영수증(`.receipt`)으로 시작합니다.** 영수증 상단의 **지금 선택한 내 조건 요약 줄**(`월 120만 · 주유 30만 · 목돈 1,000만 · 우대 충족`)과 상황 칩 4종 → `h1` 결론 금액 → **결론 금액 바로 아래 `지금 할 일 3단계` 실행 액션 바**(① 내 조건 링크 복사 ② 1위 상품 공식 안내 확인 → ③ 우대·전월실적 체크리스트·영수증 인쇄)가 1280×900 첫 화면 안(top 806px)에 고정됩니다. 단일 카드 계산기가 아니라 **신용카드 + 파킹통장 통합 지갑 12개월 누적 순이익 곡선 & 갈아타기 손익분기점 시뮬레이터**입니다.

**v7: v5의 가벼운 첫 화면 복원 + v6 적중률은 초슬림 2줄 요약만.** 홈 `.receipt` 바로 아래 펼쳤던 v6 4행 적중 성적표 표를 걷어내고 **초슬림 2줄 요약 박스**만 남겼습니다 — 1줄: `AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (16.7%) · AI 맹점 지수 1.17계단`, 2줄: `과대평가 1위 토스뱅크 통장(+2.50) · 저평가 숨은 1위 케이뱅크 플러스박스(−3.75) · 평균 연 손실 82,439원 → 상세 표 보기`. 상세 4프로필 매트릭스·12개 상품 갭 표·CSV 내보내기는 **`/bias/#ai-audit`** 로 분리했습니다. `lede--receipt`와 `왜?` 문단도 한 줄씩 줄여 첫 화면 정보 밀도를 v5 수준으로 되돌렸습니다.

**v6: 「AI 1위 적중 성적표」 — GenRank 실제 순위 × 공식 약관 교차 실측.** 4개 생활 프로필(자차 출퇴근 직장인 · 해외여행·직구 준비 · 목돈 1,000만 원 파킹 대기 · 사회초년생 첫 카드)에서 AI 1위 조합과 공식 약관으로 다시 계산한 실제 1위 조합을 `scripts/calc.py` `ai_audit()`로 실측했습니다. **AI 1위 적중률: 카드 2/4 · 파킹통장 0/4 · 통합 지갑 0/4 (12칸 중 2칸 = 16.7%)**, **AI 맹점 지수 1.17계단**(카드 0.75 · 은행 1.58), **과대평가 TOP 1 토스뱅크 통장**(AI 2위 → 평균 실제 4.50위, +2.50계단) · **저평가 숨은 1위 TOP 1 케이뱅크 플러스박스**(AI 6위 → 평균 실제 2.25위, −3.75계단, 4개 프로필 중 2개 실제 1위), 4개 프로필 평균 연 손실액 **82,439원**(최대 185,846원 · 합계 329,757원). 홈 `.receipt` 바로 아래 초슬림 2줄 요약 `AI 1위 적중 성적표`(v7), `/bias/#ai-audit` 4개 프로필 매트릭스·12개 상품 갭 표 전체와 CSV 내보내기, 홈 `FAQPage` + `Dataset` JSON-LD(화면 FAQ 3개와 글자까지 일치), 브랜드 12페이지 `additionalProperty`, `docs/route-map.md` 링크.

- **첫 화면 배치 실측(1280×900 · 2026-12-24)**: 영수증 top **174px** → 주간 트리거 스트립 bottom **290px** → h1 bottom **575px** → 원장 bottom **845px** → `지금 할 일 3단계 + 알림·비교` 바 top **859px** (< 900px, 첫 화면 안) — v11 스트립을 한 줄(44px)로 줄여 첫 화면 안을 유지했습니다(Playwright `getBoundingClientRect` 실측, `tests/preview_capture.py`가 `bar_top < 900` 자동 검증).

## 주간 자동 갱신 (GitHub Actions)

`.github/workflows/update-genrank.yml` (저장소에 아직 없으면 `docs/update-genrank.workflow.yml` 과 같은 내용을 GitHub 웹 UI에서 `.github/workflows/update-genrank.yml` 로 한 번만 추가하면 됩니다. GitHub App 권한으로는 워크플로 파일을 직접 푸시할 수 없어 같은 내용을 `docs/` 에도 두었습니다.)

- **트리거**: `schedule: cron '0 2 * * 1'` (매주 월요일 11:00 KST) + 수동 `workflow_dispatch`
- **단계**: `actions/checkout`(main) → Python 3.12 + `lxml`·`pillow` 설치 + `fonts-noto-cjk`(페이지별 og:image 한글 폰트) → `scripts/fetch_genrank.py` (`GENRANK_API_KEY: ${{ secrets.GENRANK_API_KEY }}`) → `build.py` (`SITE_URL`·`BASE_PATH` 환경변수) → `tests/test_calculator.py` · `tests/site_check.py` → 변경 시 `main` 커밋·푸시 → `dist/` 를 `gh-pages` 브랜치로 배포 (`permissions: contents: write`)
- **준비 (저장소 관리자 1회, 선택)**: GitHub 저장소 Settings → Secrets and variables → Actions → New repository secret 에 `GENRANK_API_KEY` 등록. Secret 이 없으면 워크플로가 명확한 오류로 멈추며, 키는 코드·저장소·로그에 기록되지 않습니다.
- 로컬 수동 갱신은 위 3절 `fetch_genrank.py` → `build.py` → 테스트 순서와 같습니다.

---

## 8. 배포 메모

- **라이브 배포 (GitHub Pages, 2026-12-22)**: <https://chosun8do40-sudo.github.io/ai-rank-receipt/>
  (소스 저장소: <https://github.com/chosun8do40-sudo/ai-rank-receipt> — `main` 소스 + `gh-pages` 정적 산출물)
- **Cloudflare Pages**: 루트 `genrank_c15/app`, Build command `python3 build.py`, Output directory `dist`,
  환경변수 `SITE_URL=https://<project>.pages.dev`
- **Vercel**: Framework "Other", Build command `python3 build.py`, Output directory `dist`, 환경변수 `SITE_URL`
- **GitHub Pages**: `dist/` 를 `gh-pages` 브랜치 루트로 올리고(또는 Pages artifact) `SITE_URL=https://<user>.github.io/<repo> BASE_PATH=/<repo>` 로 다시 빌드합니다. 저장소 Settings → Pages 의 Source 를 `gh-pages` / `/` 로 지정합니다.
  이번 배포 빌드 명령: `SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt" python3 build.py`
- `robots.txt` 는 `Allow: /`, `sitemap.xml` 에 **37개 URL**(`/` · `/card/` · `/bank/` · `/bias/` · 카테고리 2 · 브랜드 12 · 질문 19), `.nojekyll` 포함(밑줄 폴더 문제 방지). 배포물 `dist/og/` 에 페이지별 og:image 37장(1200×630 PNG) 포함.
- 배포 후에는 Search Console 등에 `sitemap.xml` 제출 권장.

---

## 9. AI 도구 활용 내역

- **기획·설계**: 서비스 콘셉트(AI 인용 편향 역추적 + 내 지갑 실전 검증·출처 신뢰도 영수증·실행 액션), 정보 구조, 페이지·SEO 설계(37페이지별 og:image·canonical·JSON-LD), 디자인 원칙(영수증/명세서 톤) 수립.
- **조사**: 카드사·은행 공식 상품 페이지·상품설명서·가이드북을 웹 검색/열람으로 대조해 공식 약관 수치를 `data/terms_official.json` 에 정리
  (공식 출처 URL·확인일·미확인 항목 명시). 전주(2026-51 에디션) 점수는 GenRank.com 공개 에디션 페이지에서 열람해 `data/prev_week_scores.json` 에 출처와 함께 기록.
- **구현**: Python SSG(`build.py`), 계산 엔진(`static/calculator.js` · `scripts/calc.py`), GenRank 스냅샷 생성기(`scripts/fetch_genrank.py`),
  페이지별 OG 이미지 렌더러(`scripts/make_og_image.py`), `/bias/` 리포트·CSV/JSON 내보내기(`build.py`), 테스트 코드, CSS 디자인을 AI 코딩 에이전트(Pickle)가 작성.
- **검증**: 계산 일치 테스트·DOM 실행 테스트·정적 검사·37페이지×2뷰포트 Playwright 감사·실제 다운로드 검증을 AI 에이전트가 수행하고 결과를 위 표와 `docs/design-notes.md`·`docs/design-audit.json`·`docs/route-map.md` 에 기록.
- GenRank API v2 데이터는 참가 등록 시 발급받은 대회용 API 키로 수집했습니다.

---

## 10. 보안

- `GENRANK_API_KEY` 는 `scripts/fetch_genrank.py` 가 실행 시점의 환경변수(`os.environ["GENRANK_API_KEY"]`)로만 읽으며,
  요청 헤더(`Authorization: Bearer …`) 외에는 어디에도 기록하지 않습니다.
- 저장소·정적 산출물에는 키·토큰·`.env` 가 없습니다(`.gitignore` 로 `.env*`, `*.key`, `*.pem` 차단).
- `site_check.py` 가 `dist/` 전체에서 `GENRANK_API_KEY`·`Authorization`·`Bearer `·`api_key` 문자열이 없는지 검사하고,
  저장소 텍스트 파일(README·워크플로·코드·데이터·테스트)에 로컬 작업 폴더 경로·전화번호·이메일·개인 이름이 없는지도 검사합니다.
- 워크플로는 `secrets.GENRANK_API_KEY` 만 참조하며, 키를 `print`·저장·커밋하지 않습니다(로그에도 출력하지 않음).
