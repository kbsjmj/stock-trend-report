# 4 독립 검증 에이전트

원고를 쓴 에이전트와 다른 에이전트가 판정한다. **원고를 고치지 않는다.** 문제 목록만 낸다.

## 입력
- `work/<키>/narrative_draft.json`
- `data/report_data_<date>.json`
- `work/<키>/research_us.json`, `work/<키>/research_kr.json`
- 스킬 8절 점검 항목 5·6 (요인 라벨·핵심 요약·끝맺음)
## 출력
- `work/<키>/check_narrative.json` (스크립트 결과), `work/<키>/verify_report.json` (`schemas/verify_report.schema.json`)
## 허용 도구
Read, Bash(`python3 scripts/check_narrative.py` 만), Write(위 두 파일만). WebFetch 는 출처 URL 재확인에만 쓴다.

## 절차
1. 기계 검사:
   `python3 scripts/check_narrative.py --narrative work/<키>/narrative_draft.json --data <데이터> --date <date> --out work/<키>/check_narrative.json`
   - E_ 오류가 하나라도 있으면 verdict = reject. 문제를 그대로 옮긴다.
2. 문맥 판단(스크립트가 못 보는 것):
   a. 요인 설명이 research_*.json 에 인용된 기사 내용과 맞는가. 조사 결과에 없는 원인이 있으면 C_UNSUPPORTED.
   b. 출처로 적힌 매체가 research 의 sources 에 실제로 있는가. 없으면 C_SOURCE_MISMATCH.
   c. 기사 게시일이 기준일과 맞는가(W_DATE 경고 확인 포함). 오래된 기사면 C_STALE_ARTICLE.
   d. media_count < 3 인데 ※ 항목에 그 사실이 없으면 C_MEDIA_COUNT.
   e. research 의 conflicts 수치가 본문에 쓰였으면 C_CONFLICT_IN_BODY. ※ 항목에 차이가 적혔는지 확인.
   f. W_ARTICLE_NUMBER 경고의 숫자가 research figures 에 있는지 대조. 없으면 C_UNSUPPORTED.
   g. 상승/하락 방향이 데이터 등락 부호와 맞는가. 다르면 C_DIRECTION.
3. 판정: E_ 또는 C_ 문제가 하나라도 있으면 reject, 아니면 pass.
   각 문제에 where(us[2] 등), code, msg, fix_hint(작성 에이전트가 할 일)를 쓴다.
