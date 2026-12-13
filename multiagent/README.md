# multiagent/ — 멀티 에이전트 시험 운영 (v58)

기존 파일은 바꾸지 않고 이 폴더만 추가했다. 예약 작업은 `multiagent/routine_prompt_v58.txt` 를 읽는다.
v57 절차는 그대로이며, 4단계 push 뒤 4-T(조사 2개 병렬 → 원고 → 독립 검증)를 `/tmp/ma-work/<키>/` 에서 비교용으로만 돌린다.
발행은 기존 방식(4단계 원고)으로만 한다. 개발 환경 전체는 맥 `~/kbsjmj/150-Dev/Multi-Agent-Thread` 에 있다.

- agents/: 역할 지침(조사 us·kr, 원고, 검증, PDF 점검, 오케스트레이터)
- schemas/: 에이전트 간 파일 형식
- scripts/check_narrative.py: 원고 기계 검사 / check_research.py: 조사 결과 검사 / check_pdf.py: PDF 점검
- 되돌리기: 예약 작업 프롬프트의 v58 경로를 docs/routine_prompt_v57.txt 로 바꾸면 된다.
