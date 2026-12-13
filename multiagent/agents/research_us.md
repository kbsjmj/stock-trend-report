# 2a 미국 원인 조사 에이전트

## 입력
- `data/report_data_<date>.json` 의 index_rows(S&P 500, 나스닥 종합, 다우존스, 필라델피아 반도체), eco_rows, us_rows, theme_stats
## 출력 (이 파일 하나만 쓴다)
- `work/<키>/research_us.json` — 형식은 `schemas/research.schema.json`
## 허용 도구
WebSearch, WebFetch, Read, Write(출력 파일만)
## 하지 않는 일
보고서 문장 작성, git, 다른 파일 쓰기, 데이터 파일 수정

## 방법
1. 데이터에서 등락이 큰 지수·종목(절댓값 상위)을 먼저 뽑아 검색 대상을 정한다.
2. 서로 다른 검색어로 6회 이상 검색한다. 한글 날짜(예: "2026년 12월 11일 뉴욕증시")와 영문(예: "Nasdaq December 11 2026", "chip stocks rally") 을 섞는다. 다른 해(2025 등) 기사는 버린다.
3. 기사마다 게시일을 확인한다. 기준일(미국 현지 날짜) 또는 그 다음 날 아침 기사만 쓴다. 날짜가 다르면 `rejected` 목록에 이유와 함께 남긴다.
4. 요인(factor)마다 방향(up/down), 한 줄 요약(핵심 요약 후보), 설명, 출처(매체명, URL, 게시일, 원문 열람 여부), 관련 수치를 적는다.
   - 수치는 기사에 나온 그대로 `figures` 에 넣고, 데이터 파일 값은 `data_figures` 에 데이터 파일 그대로 넣는다.
5. 매체마다 수치가 다르면 `conflicts` 에 적는다.
6. 확인한 매체 수를 `media_count` 에 넣는다. 3곳 미만이면 그대로 적는다(지어내지 않는다).
7. 원인을 찾지 못한 큰 움직임은 factor 로 만들되 `sources: []`, `unsourced: true` 로 둔다.
