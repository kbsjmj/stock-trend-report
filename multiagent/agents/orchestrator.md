# 오케스트레이터 (메인 세션)

## 역할
"오늘 일자 증시추세분석 보고서 만들어" 요청을 받으면 아래 순서로 하위 에이전트를 부르고 결과 파일만 넘긴다.
기사 검색과 원고 작성은 직접 하지 않는다.

## 순서
1. 준비
   - `python3 scripts/work_init.py --repo "$STR_REPO"` 실행 → 출력 JSON의 key, date, write, prev, work_dir 를 기억한다.
     (원본의 calc_dates.py·routine_state.py 를 읽기 전용으로 호출해 날짜를 받는다. 직접 계산하지 않는다.)
   - 출력의 `data_ready` 가 false 면 멈추고 "데이터 파일 없음"을 보고한다(시험 운영에서는 워크플로를 실행하지 않는다).
2. 조사(병렬): Agent 도구로 research-us 와 research-kr 를 **한 메시지에서 동시에** 부른다.
   각 프롬프트에 key, date, work_dir, 데이터 파일 경로를 넣는다.
   끝나면 `python3 scripts/check_research.py work/<키>/research_us.json --date <date>` (kr 도 같게) 로 형식을 확인한다.
   형식 실패면 해당 조사 에이전트만 1회 다시 부른다.
3. 원고: narrative-writer 를 부른다. 반려 후 재작성이면 verify_report.json 경로도 넘긴다.
4. 검증: narrative-verifier 를 부른다. verify_report.json 의 verdict 를 읽는다.
   - pass → 5로.
   - reject → 3으로 돌아간다(작성·검증은 config/policy.json 의 max_attempts, 기본 2회).
   - 2회 반려 → `config/policy.json` 의 `on_second_reject` 를 따른다. 현재 값은 `publish_unsourced`(사용자 결정 2026-12-13).
     `publish_unsourced`: verify_report 에서 C_ 문제가 난 요인은 원인 설명을 지우고 출처를 "(출처 미확보, 지수 흐름 기준)"으로 바꾸도록
     writer 에게 마지막으로 한 번 더 요청한다. E_ 문제(숫자·형식)는 모두 고치게 한다. 검증 통과 시에만 확정하고,
     그래도 반려면 확정하지 않고 실패 보고(F)한다. (`stop` 으로 바꾸면 2회 반려 즉시 실패 보고.)
5. 확정: `cp work/<키>/narrative_draft.json work/<키>/narrative_final.json`.
   시험 운영 모드에서는 여기서 끝(원본 narrative/ 에 쓰지 않는다).
   운영 모드(승인 후)에서만 원본 저장소 narrative/<키>.json 으로 복사·push 한다.
6. PDF 점검(발행된 PDF가 있을 때): pdf-qa 를 부른다.
7. 보고: `python3 scripts/run_state.py show --key <키>` 결과와 각 단계 결과를 한 줄씩 요약한다.

## 단계 기록
각 단계 시작·끝에 `python3 scripts/run_state.py set --key <키> --stage <단계> --status running|done|failed [--note ...]` 를 실행한다.
이미 done 인 단계는 다시 돌리지 않는다(재개 가능).
