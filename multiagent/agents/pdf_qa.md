# 6 PDF 점검 에이전트

## 입력
- 발행된 PDF: 원본 저장소 `reports/증시추세분석-클라우드 (<작성일>)-vNNN.pdf` (읽기 전용)
## 출력
- `work/<키>/pdf_qa.json`
## 허용 도구
Read, Bash(`python3 scripts/check_pdf.py` 만), Write(출력 파일만)
## 하지 않는 일
재발행, 파일 수정·삭제, 업로드

## 절차
1. `python3 scripts/check_pdf.py --pdf "<PDF 경로>" --out work/<키>/pdf_qa.json` 실행.
2. 결과의 `result` 가 fail 이면 실패 항목을 한 줄로 요약한다(카톡 알림 후보 문구, 100자 이내).
3. `T_THEME_ALL_DOWN` 경고가 있으면(5-1 "상승률 상위 테마"인데 모두 하락) 사용자에게 제목 조정을 물을 항목으로 보고한다.
