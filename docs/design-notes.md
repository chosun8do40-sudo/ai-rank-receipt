# 디자인 실측 근거 — AI 오추천 손실액 영수증 (v3 · v4 · v5 · v7 · v8 · v10 · v11 · v12 · v13 · 2026-12-28)

> 이 문서는 스크린샷을 열기 어려운 환경에서도 레이아웃·색상·여백·글꼴 수치를 바로 확인할 수 있도록, 색·타이포그래피·여백·반응형·터치 타깃·인쇄 모드를 실제 CSS 값과 Playwright Chromium 실측값으로 정리한 감사 문서입니다. 원본 측정 데이터는 `docs/design-audit.json`(레이아웃 감사) · `docs/style-measurements.json`(getComputedStyle 실측), 재현 스크립트는 `tests/preview_capture.py` · `scripts/measure_styles.py` 입니다.

## 0. 한 줄 요약 (실측)

- **37페이지 × (데스크톱 1280px / 모바일 390px) = 74회 렌더링** 전수 감사에서 **가로 넘침 최대 0px**, **콘솔 오류 0건**, 모든 페이지 `h1` 정확히 1개.
- 모바일 390px에서 **주요 터치 타깃 최소 높이 44px** (37페이지 전부 44px), 데스크톱 1280px에서 표·격자 넘침 0px.
- `@media print`에서 카드·은행·홈(영수증 3페이지)은 **비교 영수증만** 출력(머리글·바닥글 숨김), 리포트·브랜드 페이지는 머리글·바닥글만 숨기고 본문 유지(빈 페이지 방지).
- WCAG 명암비 실측: 본문 잉크 `#1C1917` on `#FAF9F6` = **16.61:1**, 딥포레스트 `#134E4A` on `#FAF9F6` = **9.00:1**, 버건디 `#9F1239` on `#FAF9F6` = **7.61:1**, 보조 muted `#57534E` on `#FAF9F6` = **7.25:1** — 텍스트 조합 전부 WCAG AA(4.5:1) 이상, 대부분 AAA(7:1) 이상.

## 0-B. v10~v13 `getComputedStyle()` 실측 표 (Playwright Chromium · 2026-12-28T11:19:03+09:00 · 1280px / 390px)

홈(`/`)·카드(`/card/`)·근거 데이터(`/bias/`) 페이지의 핵심 요소에 대해 브라우저가 실제로 계산한 스타일(`getComputedStyle()`)입니다. 원본 `docs/style-measurements.json`, 재현 `python3 scripts/measure_styles.py`, 같은 표는 README 첫 130줄에도 있습니다.

| 요소 | 선택자 | 뷰포트 | font-family | font-size | font-weight | line-height | color | background-color | padding | border-radius | min-height |
|---|---|---|---:|---:|---:|---|---|---|---:|---:|---:|
| 본문 body | `body` | 1280px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(250, 249, 246)` | 0 0 0 0 | 0px | 0 |
| 페이지 제목 h1 | `h1` | 1280px | `Noto Sans KR … sans-serif` | `44px` | 800 | `50.16px` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 0 0 0 0 | 0px | 0 |
| 핵심 결론 영수증 .receipt | `.receipt` | 1280px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 34 34 34 34 | 0px | 0 |
| 내 조건 요약 줄 .receipt-cond | `.receipt-cond` | 1280px | `Noto Sans KR … sans-serif` | `15px` | 400 | `24.3px` | `rgb(28, 25, 23)` | `rgb(241, 245, 244)` | 6 10 6 10 | 0px | 0 |
| AI 1위 적중 요약 .audit-slim | `.audit-slim` | 1280px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 14 20 14 20 | 0px | 0 |
| 주요 버튼 .btn--primary | `.btn--primary` | 1280px | `Noto Sans KR … sans-serif` | `14px` | 700 | `17.5px` | `rgb(250, 249, 246)` | `rgb(19, 78, 74)` | 10 14 10 14 | 0px | 44 |
| 저장·비교 버튼 .btn--secondary.btn--sm | `[data-act="save-cond"]` | 1280px | `Noto Sans KR … sans-serif` | `14px` | 700 | `17.5px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 10 14 10 14 | 0px | 44 |
| 상황 칩 .chip | `.chip--situation` | 1280px | `Noto Sans KR … sans-serif` | `14px` | 700 | `18.2px` | `rgb(250, 249, 246)` | `rgb(19, 78, 74)` | 8 12 8 12 | 0px | 36 |
| 실행 액션 바 .action-bar--steps | `.action-bar--steps` | 1280px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(250, 249, 246)` | 14 16 14 16 | 0px | 0 |
| 데이터 출처 캡션 .api-map | `.api-map` | 1280px | `Noto Sans KR … sans-serif` | `12.5px` | 400 | `19.375px` | `rgb(68, 64, 60)` | `rgb(255, 255, 255)` | 10 12 10 12 | 0px | 0 |
| 전환 선택 select | `select[data-cur-card]` | 1280px | `Noto Sans KR … sans-serif` | `13.5px` | 400 | `normal` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 6 8 6 8 | 0px | 44 |
| 숫자 입력 input[type=number] | `input[type="number"]` | 1280px | `Noto Sans Mono CJK KR … monospace` | `16px` | 400 | `normal` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 3 2 3 2 | 0px | auto |
| 데이터 표 table.data-table | `table.data-table` | 1280px | `Noto Sans KR … sans-serif` | `13px` | 400 | `21.06px` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 0 0 0 0 | 0px | 0 |
| 본문 body | `body` | 390px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(250, 249, 246)` | 0 0 0 0 | 0px | 0 |
| 페이지 제목 h1 | `h1` | 390px | `Noto Sans KR … sans-serif` | `28px` | 800 | `31.92px` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 0 0 0 0 | 0px | 0 |
| 핵심 결론 영수증 .receipt | `.receipt` | 390px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 18 14 18 14 | 0px | 0 |
| 내 조건 요약 줄 .receipt-cond | `.receipt-cond` | 390px | `Noto Sans KR … sans-serif` | `15px` | 400 | `24.3px` | `rgb(28, 25, 23)` | `rgb(241, 245, 244)` | 6 10 6 10 | 0px | 0 |
| AI 1위 적중 요약 .audit-slim | `.audit-slim` | 390px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 18 14 18 14 | 0px | 0 |
| 주요 버튼 .btn--primary | `.btn--primary` | 390px | `Noto Sans KR … sans-serif` | `14px` | 700 | `17.5px` | `rgb(250, 249, 246)` | `rgb(19, 78, 74)` | 10 14 10 14 | 0px | 44 |
| 저장·비교 버튼 .btn--secondary.btn--sm | `[data-act="save-cond"]` | 390px | `Noto Sans KR … sans-serif` | `14px` | 700 | `17.5px` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 10 14 10 14 | 0px | 44 |
| 상황 칩 .chip | `.chip--situation` | 390px | `Noto Sans KR … sans-serif` | `14px` | 700 | `18.2px` | `rgb(250, 249, 246)` | `rgb(19, 78, 74)` | 6 11 6 11 | 0px | 44 |
| 실행 액션 바 .action-bar--steps | `.action-bar--steps` | 390px | `Noto Sans KR … sans-serif` | `16px` | 400 | `25.92px` | `rgb(28, 25, 23)` | `rgb(250, 249, 246)` | 14 16 14 16 | 0px | 0 |
| 데이터 출처 캡션 .api-map | `.api-map` | 390px | `Noto Sans KR … sans-serif` | `12px` | 400 | `18.6px` | `rgb(68, 64, 60)` | `rgb(255, 255, 255)` | 8 10 8 10 | 0px | 0 |
| 전환 선택 select | `select[data-cur-card]` | 390px | `Noto Sans KR … sans-serif` | `13.5px` | 400 | `normal` | `rgb(28, 25, 23)` | `rgb(255, 255, 255)` | 6 8 6 8 | 0px | 44 |
| 숫자 입력 input[type=number] | `input[type="number"]` | 390px | `Noto Sans Mono CJK KR … monospace` | `16px` | 400 | `normal` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 3 2 3 2 | 0px | auto |
| 데이터 표 table.data-table | `table.data-table` | 390px | `Noto Sans KR … sans-serif` | `13px` | 400 | `21.06px` | `rgb(28, 25, 23)` | `rgba(0, 0, 0, 0)` | 0 0 0 0 | 0px | 0 |

- **v8 신설 요소의 실측 규격**: `.action-bar--steps` = 바탕 `#FAF9F6`, 1px 테두리 `#1C1917`, padding 14 16 · `[data-act="save-cond"]`(저장·비교 버튼 `.btn--secondary.btn--sm`) = 14px/700, padding 10 14, min-height 44px · `.api-map`(데이터 출처 분리 캡션) = 12.5px/400, padding 10 12, 모바일 12px·padding 8 10 · `.cond-save`(저장 조건 비교 박스) = 흰 바탕·1px `#1C1917` 테두리·padding 8 10, `.cond-compare` 13px/1.55 · `.gr-inline`(원장 행 인라인 GenRank.com 링크) = 13px `#134E4A` 밑줄.
- **v10 갱신 요소의 실측 규격**: `.receipt > .paper-head` margin-bottom 6px(v11) · `.receipt-cond`(지금 선택한 내 조건 요약 줄) = 15px/400·줄간격 24.3px·padding 6 10·바탕 `#F1F5F4` · `.audit-slim`(AI 1위 적중 성적표 초슬림 2줄 요약) = padding 14 20(모바일 18 14)·바탕 `#FFFFFF`·1px `#1C1917` 테두리, `.audit-line` 13.5px/1.5(모바일 13px), 1280px 실측 높이 **125px** · 출처 `GenRank.com` 인라인 링크와 `/bias/#ai-audit` 상세 표 링크 포함 · 첫 화면 실행 액션 바 top **859px**(1280×900, `< 900px`).
- **v11 신설 요소의 실측 규격**: `.receipt-strip`(영수증 헤더 바로 아래 주간 트리거 스트립 `data-receipt-strip`) = 12.5px·padding 5 10·1px `#1C1917` 테두리·흰 바탕, 1280px에서 한 줄 높이 **44px**(top 246 → bottom 290)·`.strip-ics` 버튼 최소 높이 32px(모바일 44px)·`.diff-line`(영수증 아래 차별점 한 줄 `data-diff-line`) = 13px·패딩 8 12·점선 테두리 높이 61px·`.gr-name` 인라인 링크 = 상속 색·아래줄 `#A8A29E`·`.brand-list` 1열(각 li 498px, `a.brand-main` 413px + `a.brand-gr` 77px)·`.links-table` 7행(모바일은 `.table-scroll` 안 가로 스크롤, 문서 넘침 0px).
- **v12 신설 요소의 실측 규격**: `#design-rules`(`data-design-rules`) = 스와치 4칸(`.swatches` 22px 정사각 #FAF9F6·#1C1917·#134E4A·#9F1239, 모바일 2열) + `.rules-table` 7행(글꼴 계층·모서리·선·폭·여백·모바일 390px 배치·첫 화면·인쇄·쓰지 않는 것) · `data-screens` `.shot-grid` 2열(모바일 1열) 캡처 6장 `assets/shots/*.png` `loading="lazy"`(640×450 · 390×844 · 420×1209) · `#states`(`data-states`) `.states-table` 3행(`data-state="empty|slow|error"`) · `data-scenario-matrix` `.scenario-table` 4행(차이 185,846 · 11,453 · 113,846 · 18,612원) · `.api-map-paths` 7경로 · 첫 화면 실측: 머리글 **66px**(데스크톱) / **101px**(모바일 390px — 한 줄 브랜드 + 한 줄 메뉴) · 영수증 top **174px** → 스트립 bottom 290px → h1 bottom **551px** → 원장 bottom **821px** → 지금 할 일 3단계 바 top **835px**(< 900px) · 중복 kicker 줄 제거 · 데모 링크는 `#states` 섹션으로 이동
- **32회 렌더링 감사** (16페이지 × 1280px/390px · `2026-12-24T01:16:19+09:00` · `docs/design-audit.json`): 가로 넘침 최대 **0px / 0px** · 콘솔 오류 **0건** · `h1` 1개(16/16) · 모바일 터치 최소 **44px** · 인쇄 5페이지 · CSV/JSON 다운로드 5/5 · 홈 `.ics` 다운로드 2/2(1,823B, CRLF 47개·줄 접기 확인) · 저장 조건 diff 문구·새로고침 유지·덮어쓰기·지우기 모두 Playwright 검증 통과.
- **화면 캡처 16장(`docs/screenshots/`)**: `home-desktop.png`·`home-mobile.png`·`receipt-desktop.png`·`receipt-mobile.png`·`cond-save-desktop.png`(저장 조건 대비 인라인 diff)·`switch-desktop.png`·`switch-mobile.png`·`card-desktop.png`·`card-mobile.png`·`bank-desktop.png`·`bank-mobile.png`·`bias-desktop.png`·`bias-mobile.png`·`citation-trace-desktop.png`·`citations-desktop.png`·`questions-desktop.png`

## 1. 팔레트와 WCAG 명암비 실측

종이 영수증/금융 명세서 톤. 보라·파랑 그라데이션, 이모지, 색 띠 카드, 글래스모피즘(backdrop-filter)은 CSS와 `site_check.py`에서 금지해 빌드마다 검사합니다.

| 색 이름 | Hex | 용도 | 배경 | 실측 명암비 | WCAG 판정 |
|---|---|---|---|---:|---|
| 종이 (paper) | `#FAF9F6` | 페이지 바탕, 버튼 위 글자 | — | — | — |
| 잉크 (ink) | `#1C1917` | 본문·제목·원장 숫자 | `#FAF9F6` | **16.61:1** | AAA |
| 잉크 (ink) | `#1C1917` | 영수증 패널 본문 | `#FFFFFF` | **17.49:1** | AAA |
| 보조 잉크 (ink-2) | `#44403C` | 리드·설명 문단 | `#FAF9F6` | **9.76:1** | AAA |
| 뮤트 (muted) | `#57534E` | 캡션·메타·출처 | `#FAF9F6` | **7.25:1** | AAA |
| 뮤트 (muted) | `#57534E` | 캡션·메타·출처 | `#FFFFFF` | **7.63:1** | AAA |
| 페인트 (faint) | `#78716C` | 각주·보조 라벨 | `#FFFFFF` | **4.80:1** | AA |
| 딥포레스트 (forest) | `#134E4A` | 링크·키커·1위 강조·증가(+) | `#FAF9F6` | **9.00:1** | AAA |
| 딥포레스트 (forest) | `#134E4A` | 본문 링크·태그 | `#FFFFFF` | **9.48:1** | AAA |
| 버건디 (burgundy) | `#9F1239` | 주의·경고·인용 편향 수치 | `#FAF9F6` | **7.61:1** | AAA |
| 버건디 (burgundy) | `#9F1239` | 인용 편향 수치·경고 | `#FFFFFF` | **8.02:1** | AAA |
| 버튼 글자 on 딥포레스트 | `#FAF9F6` on `#134E4A` | 주요 버튼·선택 칩 | — | **9.00:1** | AAA |
| 선택 칩 보조 글자 | `#D7EBE8` on `#134E4A` | 상황 칩 `aria-pressed="true"` 서브텍스트 | — | **7.64:1** | AAA |
| 상태 패널 | `#1C1917` on `#FBF3F4` | 빈 결과·오류 배너 | — | **16.01:1** | AAA |
| 주의 콜아웃 | `#1C1917` on `#F4F2EE` | 주의점·경고 박스 | — | **15.64:1** | AAA |

- 계산식: WCAG 2.x 상대 휘도 `L = 0.2126R + 0.7152G + 0.0722B`(sRGB 0.03928 이하 선형), 대비 `(L1+0.05)/(L2+0.05)`.
- 규칙선(`--rule #D6D3D1`, `--rule-soft #E7E5E4`)은 비텍스트 장식 요소로 3:1 기준을 적용하지 않으며, 정보는 항상 텍스트·숫자로 중복 표기합니다.

## 2. 타이포그래피

- 글꼴 스택: 본문 `"Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif` / 숫자·라벨 `"Noto Sans Mono CJK KR", ui-monospace, Menlo, Consolas, monospace` (`font-variant-numeric: tabular-nums`). 외부 CDN·웹폰트 요청 없음(오프라인에서도 동일).
- 한국어 줄바꿈: `word-break: keep-all; overflow-wrap: anywhere` — 단어 중간 줄바꿈을 막고 긴 URL·도메인만 안전하게 끊습니다.
- 기준 크기 16px, 본문 줄간격 1.62.

| 역할 | 선택자 | 글자 크기 | 줄간격 / 굵기 / 자간 |
|---|---|---|---|
| 페이지 제목 | `h1` | `clamp(32px, 5.4vw, 56px)` | 1.12 / 800 / −0.04em |
| 섹션 제목 | `h2` | `clamp(21px, 2.6vw, 27px)` | 1.25 / 700 / −0.03em |
| 카드·결과 제목 | `h3` | 19px | 1.3 / 700 / −0.02em |
| 리드 문장 | `.lede` | `clamp(16px, 1.9vw, 19px)` | 1.62 / 400 / `max-width: 66ch` |
| 키커(모노) | `.kicker` | 12px | 모노 / 0.06em / `--forest` |
| 원장 행 이름 | `.ledger dt` | 14px | `--muted` |
| 원장 총계 숫자 | `.ledger .row--total dd` | 21px (모바일 19px) | 700 / 모노 |
| 큰 결론 숫자 | `.ledger .row--big dd` | `clamp(24px, 3.4vw, 32px)` | 700 / 모노 |
| 표 본문 | `.data-table` | 13px (숫자 12.5px) | 1.5 |
| 작은 각주 | `.small` | 13px | — |

## 3. 간격·여백 체계

| 항목 | 값 |
|---|---|
| 최대 콘텐츠 폭 | `--max: 1120px` (`.wrap`), 읽기 단락 `.narrow: 860px` |
| 좌우 패딩 | `clamp(16px, 4vw, 40px)` — 390px에서 16px, 1280px에서 40px |
| 섹션 상단 여백 | `clamp(40px, 6vw, 68px)` |
| 영수증 패널 패딩 | `clamp(20px, 3.2vw, 34px)` → 390px에서 18px/14px(≤420px 규칙) |
| 히어로 상단 여백 | `clamp(34px, 6vw, 72px)` |
| 원장 행 간격 | 상하 9px + 점선 구분선 1px |
| 표 셀 패딩 | 7px 6px, 헤더 하단 2px 실선 |
| 터치 타깃 | 모바일에서 버튼·칩·내비·체크리스트 행·접기 요약·목록 링크 `min-height: 44px` |
| 결과 그리드 | 홈 상황 칩 4종(≤720px 1열), 통계 카드 4열 → 900px 2열 → 720px 1열 |
| 패널 구분 | 실선 1px `--ink`, 점선 `dashed #a8a29e`, 원장 점선 `dotted --rule` |

## 4. CSS 변수와 구성

- `static/style.css` **717줄**, CSS 변수 13개:
  `--paper #faf9f6`, `--white #ffffff`, `--ink #1c1917`, `--ink-2 #44403c`, `--muted #57534e`, `--faint #78716c`, `--rule #d6d3d1`, `--rule-soft #e7e5e4`, `--forest #134e4a`, `--burgundy #9f1239`, `--mono`, `--sans`, `--max`.
- 공통 요소: `.paper`(영수증 패널), `.paper-head`(모노 헤더 + 점선), `.ledger`(원장 행), `.tag`(정사각 태그), `.btn`, `.chip`, `.state-panel`(상태 안내), `.table-scroll` + `.data-table`(/bias/ 전수 표), `.stat-grid`(/bias/ 핵심 발견 4칸), `.export-bar`(내보내기 버튼).
- 그라데이션·`backdrop-filter` 미사용(`site_check.py`가 `gradient(`·`backdrop-filter` 문자열을 빌드 산출물에서 검사), 이모지 미사용(`site_check.py`가 HTML 텍스트의 이모지 코드포인트를 검사). `→`·`←`·`▲`·`▼` 같은 텍스트 기호만 허용.
- 강조색은 의미와 1:1로 묶습니다: 딥포레스트 = 1위·증가·공식, 버건디 = 경고·감소·인용 편향(공식 대비 블로그 배율).

## 5. 반응형 브레이크포인트

| 브레이크포인트 | 적용 규칙 |
|---|---|
| `@media (max-width: 900px)` | `.stat-grid` 4열 → 2열 |
| `@media (max-width: 720px)` | `.stat-grid` 1열, `.brand-list` 1열, `.trace-grid` 1열, `.hero-actions .btn`·`.export-bar .btn` 100% 폭, `.chip`·`.masthead nav a`·`.masthead .brand`·`.result-links a`·`.link-list li a`·`.q-list a`·`.pager a` `min-height: 44px`, 입력 필드 2열(`1fr 132px`) 재배치, `.cite-row` 2행 그리드(`domain count` / `track track`), `.kv` 112px 라벨 · **v12 머리글 한 줄**: `.masthead .wrap` 세로 flex, `.brand` 19px `white-space: nowrap`·`.brand-no` 숨김, `.masthead nav` `flex-wrap: nowrap; overflow-x: auto` 한 줄(높이 101px, v11 약 400px), `.swatches` 2열, `.shot-grid` 1열 |
| `@media (max-width: 420px)` | `.paper` 패딩 18px 14px, `.brand` 18px, 내비 12.5px·gap 10px(390px에서 5개 메뉴 모두 한 줄에 들어감), 입력 필드 `1fr 116px`, `.kv` 1열 |
| `@media print` | 아래 7절 참고 |

- `/bias/`의 9열 전수 표는 `.table-scroll { overflow-x: auto }` 안에서만 가로 스크롤됩니다. 문서(document) 가로 넘침은 390px에서도 0px입니다.

## 6. Playwright Chromium 실측 감사 (37페이지 × 2뷰포트 = 74회)

- 측정 일시: **2026-12-26T09:50:29+09:00** · 브라우저: **Playwright Chromium headless 160.0.8195.19**
- 스크립트: `python3 genrank_c15/app/tests/preview_capture.py` (결과 원본: `docs/design-audit.json`)
- 측정 항목: `document.documentElement.scrollWidth − clientWidth`(가로 넘침 px), 콘솔 `error`·`pageerror` 수, `h1` 개수, `meta[property="og:image"]` 페이지별 값, 모바일 터치 타깃 최소 높이, `@media print` 전환, CSV/JSON 다운로드 4종.

### 6-1. 요약 수치

| 지표 | 실측값 |
|---|---:|
| 감사 페이지 수 | 16 |
| 데스크톱 1280px 렌더링 | 16회 |
| 모바일 390px 렌더링 | 16회 |
| 데스크톱 가로 넘침 최대 | **0px** |
| 모바일 가로 넘침 최대 | **0px** |
| 콘솔 오류 합계 | **0건** |
| `h1` 개수 = 1인 페이지 | **16 / 16** (양 뷰포트) |
| 모바일 주요 터치 타깃 최소 높이 | **44px** (16페이지 전부) |
| `/bias/` CSV·JSON 실제 다운로드 | **5 / 5 성공** (JSON 61,509B · domains CSV 14,108B · questions CSV 5,290B · weekly CSV 1,620B · audit CSV 1,144B) |

### 6-2. 37페이지 전수 표 (overflow · console · touch)

| 페이지 | 데스크톱 1280px 넘침 | 모바일 390px 넘침 | 모바일 최소 터치 | 콘솔 오류 | `h1` |
|---|---:|---:|---:|---:|---:|
| `/` (표지·미니 검산기) | 0px | 0px | 44px | 0 | 1 |
| `/card/` (카드 손익 영수증) | 0px | 0px | 44px | 0 | 1 |
| `/bank/` (예치금 이자 영수증) | 0px | 0px | 44px | 0 | 1 |
| `/bias/` (근거 데이터 — AI 인용 편향 역추적·주간 변동) | 0px | 0px | 44px | 0 | 1 |
| `/brands/shinhan-mr-life/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/shinhan-deep-oil/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/samsung-mileage-platinum/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/hana-travlog/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/hyundai-zero-edition3/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/shinhan-sol-travel-check/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/kakao-bank/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/toss-bank/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/kb-kookmin/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/shinhan-bank/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/hana-bank/` | 0px | 0px | 44px | 0 | 1 |
| `/brands/k-bank/` | 0px | 0px | 44px | 0 | 1 |

- 터치 타깃 측정 대상(모바일 390px, 보이는 요소만): `button`, `.btn`, `.chip`, `.masthead nav a`, `.masthead .brand`, `.ck-list label`, `details.assumptions > summary`, `.checklist-panel > summary`, `.brand-list a`, `.result-links a`, `.link-list li a`, `.q-list a`, `.pager a`. 문장 속 인라인 링크는 WCAG 2.5.8의 인라인 예외로 집계하지 않았습니다.
- v4 홈 검증: 이번 주 변동 배너(20.7점 스윙·D-9) · `.receipt` 손실액 +185,846원 · 인라인 SVG 폴리라인 2개·`흑자 전환 1개월` · select 변경 시 손익분기(+360,678원)와 곡선 갱신 · 이미 1위 선택 시 0원 안내.
- 모바일 미니 검산기 조작 후에도 가로 넘침 0px, `prefers`/터치 이벤트 오류 0건.

### 6-3. 실제 브라우저 기능 검증(같은 실행에서 통과)

- 홈 상황 칩 4종 클릭 → DOM 금액·이유 문장·URL `?scenario=` 일치, 링크 복사 클립보드 확인, 체크리스트 `localStorage` 새로고침 유지.
- `/card/`: 공과금 50만 입력 → 합계 1,300,000원·경고 노출·Deep Oil 407,000원 → 리셋, 0원 빈 상태 안내 + 원클릭 복원, 월 30만원 미만 안내, URL 복원(650,000원), 잘못된 쿼리 2개 보정(1,000,000원), 공식 링크, 체크리스트, 링크 복사, 인쇄 영수증.
- `/bank/`: 200만원 → KB 67,680원, 우대 해제 1,692원, 리셋 153,126원, 0원 빈 상태 복원, 1.5억원 예금자보호 경고, URL 복원(`prefer=0`), 인쇄 영수증.
- `/bias/`: 내보내기 버튼 4종 클릭 → 실제 파일 다운로드 4/4, 파일명·UTF-8 BOM(CSV)·행 수(41/20/17)·JSON 도메인 40·질문 19 확인, 상태 문구 `저장됨: <파일명>` 표시.
- v8 홈: `.receipt` 원장 4개 행 인라인 GenRank.com 링크(상황 칩 변경 시 href 갱신) · `내 조건 저장·비교` 클릭 → localStorage 스냅샷(`loss` 185,846 · `bestTotal` 560,126) → 상황 칩을 해외여행·직구로 바꾸면 `저장 조건 대비 −174,393원/년 (AI 오추천 손실액 185,846원 → 11,453원)` 인라인 diff → 새로고침 후에도 유지 → 덮어쓰기·지우기 · `알림 일정(.ics) 내려받기` 클릭 → `genrank-c15-reminders.ics` 실제 다운로드(프로모션 종료 `DTSTART;VALUE=DATE:20261231` + 매주 월요일 09:00 `RRULE:FREQ=WEEKLY;BYDAY=MO`) · 데이터 출처 분리 캡션(홈·`/bias/` `data-api-map`).
- v10 홈: 첫 화면은 별도 진입 블록 없이 `.receipt` 단일 결론 영수증으로 시작하고(`여는 순간` 문장 + 결론 금액 + `지금 할 일 3단계` 바 top 820px < 900px), 영수증 바로 아래 `AI 1위 적중 성적표` 2줄 요약이 `scripts/calc.py ai_audit()` 실측값(AI 1위 적중률 12칸 중 2칸 = 16.7% · AI 맹점 지수 1.17계단 · 과대평가 1위 토스뱅크 통장 +2.50 · 저평가 숨은 1위 케이뱅크 플러스박스 −3.75 · 4개 프로필 평균 연 손실 82,439원 · 합계 329,757원 · 최대 185,846원)과 출처 GenRank.com 인라인 링크·`/bias/#ai-audit` 상세 표 링크를 표시하며, 높이 125px(초슬림)입니다.
- v11 홈: 주간 트리거 스트립(`측정 주 2026-12-20 · 다음 갱신 12/28(월) 09:00 KST · 프로모션 D-7 · 2026-12-31 종료 · 알림 .ics 받기` 버튼 → 실제 `genrank-c15-reminders.ics` 다운로드) · 새 `.lede--receipt` 문장(신규 카드·파킹통장 발급 직전 밤) · `data-diff-line` 차별점 한 줄(통합 지갑 12개월 누적 순이익 곡선 · 갈아타기 손익분기점 1개월째 흑자 전환 · AI 1위 적중 성적표 16.7% (2/12) `ai_audit()` 실측) · 적중 요약 2줄 상품별 `a.gr-name` 링크(토스뱅크·케이뱅크) 2개 + 카테고리 링크 3개 · Top 6 점수 `a.score` 12개 · 브랜드 12개 `a.brand-gr` 12개 · 카드·은행 결과 6행 `a.rank`·`result-meta a` 링크 · `/bias/#genrank-links` 매핑 표 7행 + 브랜드 12개 `/ko-kr/e/` + 질문 19개 `/ko-kr/q/` 링크 · 주간 변화 16행·프로필 16개·상품 12개 행별 링크 · `bar_top` 859px < 900px · 가로 넘침 0px · 콘솔 오류 0건.
- v12 홈: `#design-rules` 꾸밈 규칙(스와치 4 · 규칙 표 7행 · 'WCAG'·'16.61:1'·'border-radius: 0px'·'top 835px') · 화면 자료 6장 이미지 로드(`naturalWidth>0` · `loading="lazy"`) · `#states` 예외 상태 3종 표(행 3 · 데모 링크 `?empty=1`/`?slow=1`/`?error=1`) · `data-api-map` 호출 API 경로 7개 · `data-scenario-matrix` 4행(모두 다른 차이 금액, `calc.wallet_view` 값과 일치) · `/?scenario=parking` → receiptLoss `+113,846원`·bestTotal `488,126원` · `?error=1`(홈·카드·은행) `API 오류 — …` 배너 + `다시 시도` 버튼, 4.2초 뒤에도 느린 응답 문구로 덮이지 않음, `__c15ready === false` · 모바일 머리글 101px(≤120) · 메뉴 한 줄(넘침 0px) · 가로 넘침 0px · 콘솔 오류 0건.
- 콘솔 오류 0건은 위 32회 렌더링과 모든 상호작용을 합친 누적값입니다.

## 7. `@media print` 검증

- 영수증 페이지(`/`, `/card/`, `/bank/`)는 `<body class="has-print-receipt">`로 표시되고, 인쇄 시 `main > *:not(.print-receipt)`를 숨겨 **AI 1위 vs 내 1위 비교 영수증만** 출력합니다(조건 요약·금액·차이·순위 갭·측정 주·출처: GenRank.com·약관 확인일·인쇄 시각·머리글/바닥글 숨김).
- 영수증이 없는 `/bias/`·브랜드 페이지는 머리글(`.masthead`)·바닥글(`.site-footer`)만 숨기고 본문을 그대로 출력합니다(v3에서 빈 인쇄 페이지가 되지 않도록 `body.has-print-receipt` 조건으로 수정).

| 페이지 | `.print-receipt` 보임 | 머리글 숨김 | 인쇄 내용 |
|---|---|---|---|
| `/` | 예 | 예 | 통합 지갑 비교 영수증(카드+파킹통장) |
| `/card/` | 예 | 예 | 신한카드 Deep Oil·407,000원·AI 1위 대비 비교 문구 포함 |
| `/bank/` | 예 | 예 | 케이뱅크 153,126원 포함 비교 문구 |
| `/bias/` | — (영수증 없음) | 예 | 본문 `h1` 보임 (빈 페이지 아님) |
| `/brands/shinhan-mr-life/` | — (영수증 없음) | 예 | 본문 `h1` 보임 (빈 페이지 아님) |

## 8. 재현 방법

```bash
# 1) 빌드 (16페이지 + 페이지별 og:image 16장 1200×630 생성)
SITE_URL="https://chosun8do40-sudo.github.io/ai-rank-receipt" BASE_PATH="/ai-rank-receipt" \
  python3 genrank_c15/app/build.py
# 2) 실측 감사 + 스크린샷 + design-audit.json 갱신 (Playwright Chromium 필요)
python3 genrank_c15/app/tests/preview_capture.py
```

- `preview_capture.py`는 Chromium headless에서 16페이지 × 2뷰포트를 돌며 `docs/design-audit.json`을 갱신하고, `docs/screenshots/`의 데스크톱 1280px·모바일 390px 캡처(`home`·`card`·`bank`·`bias` + `receipt`·`switch` + 역추적/출처/질문 섹션)를 다시 저장합니다.
- `python3 scripts/measure_styles.py`는 같은 dist를 서빙해 `getComputedStyle()` 실측 표를 `docs/style-measurements.json`·`docs/style-measurements.md`로 저장합니다.
- 한계: 실측은 Linux Chromium headless 기준이며, 실제 기기 글꼴 힌팅·iOS Safari 렌더링은 다를 수 있습니다. 터치 타깃은 위 측정 대상 선택자 기준이고 문장 속 인라인 링크는 제외했습니다. PNG 스크린샷은 README 상단에 표시되며, 이 문서의 표가 그 이미지의 텍스트 대체 근거입니다.


## 9. v13 — 「AI 맹점 감사 영수증」 첫 화면 재설계 · 390×844 모바일 뷰포트 실캡처 · 카테고리/질문 페이지

### 9-1. 첫 화면(above the fold) 실측 — Playwright `getBoundingClientRect` (2026-12-28)

| 요소 | 데스크톱 1280×900 (top–bottom px) | 모바일 390×844 (top–bottom px) |
|---|---:|---:|
| 머리글 `.masthead` | 0–66 | 0–101 |
| 영수증 `.receipt` 시작 | 84 | 109 |
| 한 줄 결론 `h1.receipt-h1` | 156–257 | 216–345 |
| 4개 상황 칩 `.scenario-chips` | 310–362 | 413–518 |
| 손실 원장 `.ledger--core` | 370–566 | 526–795 |
| 「AI 맹점 감사 영수증」 `[data-ai-audit]` | 578–724 | 805–1022 |
| 지금 할 일 3단계 `[data-action-bar="home"]` | **736–1092** | 1034–1620 |
| 주간 트리거 스트립 `.receipt-strip` | 1092–1136 | 1620–1740 |
| 조건 요약 `.receipt-cond` | 1144–1230 | 1748–1920 |
| 이번 주 변동 배너 `.week-banner` | 4755–4845 | 8097–8233 |

- 390×844 첫 화면에 **한 줄 결론(h1) · 4개 상황 칩 · 손실 원장(+185,846원) · AI 맹점 감사 영수증 첫 줄**이 모두 들어옵니다(h1 bottom 345px · 칩 bottom 518px · 원장 bottom 795px · 감사 영수증 top 805px).
- 데스크톱은 `지금 할 일 3단계` 바 top **736px** (< 900px), v12(835px)보다 99px 올라왔습니다 — 이번 주 변동 배너를 영수증 아래로 내리고 중복 머리 문구를 정리한 결과입니다.
- 모바일에서 원장 행(`.ledger--core .row`)은 1열 스택(dt 위 · 금액 아래 오른쪽 정렬)으로 바꿔 긴 상품명이 좁은 칸에서 꺾이지 않게 했습니다.

### 9-2. v13 화면 캡처 (docs/screenshots/)

- `home-fold-desktop.png` (1280×900 뷰포트) · `home-fold-mobile.png` (390×844, 2배율) · `mobile-receipt.png` (해외여행 칩 전환 후 390×844)
- `state_empty.png` · `state_slow.png` · `state_error.png` (예외 상태 3종, 390×844) · `bias-mobile-fold.png` (390×844)
- 홈 `#states` 표 아래 `data-state-shots` 그리드와 `#design-rules` `data-screens`(10장 그리드, `assets/shots/*.png`, `loading="lazy"`)에서 로드 확인.

### 9-3. v13 새 페이지

- 카테고리 2페이지 `/category/creditcards/` · `/category/banks/` — GenRank 순위 20개 표(행마다 GenRank.com 개별 링크), 상위 6개 공식 약관 검산, 질문별 페이지 링크, 고유 `title`·`meta description`·`og:image`(`og/og-category-*.png`).
- 질문 19페이지 `/q/{slug}/` — 질문 문구, 질문 랭킹 점수·유형·상태, AI 모델별 1위 추정 표, 같은 카테고리 순위·질문 링크, 이전/다음 질문. 고유 `title`·`meta description`·`og:image`(`og/og-q-*.png`).
