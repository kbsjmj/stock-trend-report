#!/usr/bin/env python3
"""발행 PDF 기계 점검 — PDF 점검 에이전트(6단계)가 실행한다. PDF는 읽기만 한다.

사용: python3 scripts/check_pdf.py --pdf "증시추세분석-클라우드 (20261212)-v001.pdf" [--data report_data_기준일.json] [--out 결과.json]
필요: pymupdf (pip install pymupdf)

검사 (스킬 3절·8절)
  P_PAGES        쪽수 9~11 (약 10쪽)
  P_FONT         한글 글자의 95% 이상이 NanumGothic (영문·숫자는 Chrome 대체 글꼴이 쓰여 제외)
  P_TITLE_51     "상승률 상위 테마" 제목이 있음
  P_ALIGN        "평균"(평균 등락률 열)과 "관련"(관련 종목 열)의 x 좌표가 같음(±1pt, 기준 약 163.5pt)
  P_DISCLAIMER   마지막 면책 문구가 있음
  T_THEME_ALL_DOWN (경고) 데이터의 상위 테마 5개가 모두 하락 → 제목 조정 여부를 사용자에게 묻는다
"""
import argparse
import collections
import json
import sys

DISCLAIMER = "본 보고서는 공개 정보를 요약한 것이며 투자 권유가 아닙니다."
ALIGN_X = 163.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--data")
    ap.add_argument("--out")
    a = ap.parse_args()
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # 예전 이름

    doc = fitz.open(a.pdf)
    problems, info = [], {}
    info["pages"] = doc.page_count
    if not 9 <= doc.page_count <= 11:
        problems.append({"code": "P_PAGES", "msg": f"쪽수 {doc.page_count} (기대 약 10쪽)"})

    chars = collections.Counter()
    full_text = []
    align_pages = []
    for pno, page in enumerate(doc):
        d = page.get_text("dict")
        for b in d["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    n = sum(1 for ch in s["text"] if "\uac00" <= ch <= "\ud7a3")  # 한글 글자만 센다
                    if n and not s["font"].startswith("Type3"):  # Type3 = 차트(matplotlib) 글자, 제외
                        chars[s["font"].split("+")[-1]] += n
        full_text.append(page.get_text())
        words = page.get_text("words")
        avg = [round(w[0], 1) for w in words if w[4] == "평균" and 100 < w[0] < 300]  # 표 열 머리글
        rel = [round(w[0], 1) for w in words if w[4] == "관련"]
        if avg:
            align_pages.append({"page": pno + 1, "평균_x": avg, "관련_x": rel})
    # 기준: 5-2 "관련 종목" 열 시작(약 163.5pt). 문서에서 찾으면 그 값을 쓴다.
    rel_all = [x for p in align_pages for x in p["관련_x"] if abs(x - ALIGN_X) <= 2.0]
    ref = rel_all[0] if rel_all else ALIGN_X
    for p in align_pages:
        p["ok"] = all(abs(x - ref) <= 1.0 for x in p["평균_x"])
    total = sum(chars.values()) or 1
    nanum = sum(v for k, v in chars.items() if "NanumGothic" in k)
    info["fonts"] = {k: v for k, v in chars.most_common()}
    info["nanum_ratio"] = round(nanum / total, 3)
    if nanum / total < 0.95:
        problems.append({"code": "P_FONT", "msg": f"NanumGothic 비율 {nanum/total:.0%}"})

    text = "\n".join(full_text)
    if "상승률 상위 테마" not in text:
        problems.append({"code": "P_TITLE_51", "msg": "'상승률 상위 테마' 제목 없음"})
    info["align"] = align_pages
    if not align_pages or not all(p["ok"] for p in align_pages):
        problems.append({"code": "P_ALIGN", "msg": "'평균'과 '관련' 시작 위치가 다름(또는 찾지 못함)"})
    if DISCLAIMER not in text.replace("\n", " "):
        problems.append({"code": "P_DISCLAIMER", "msg": "면책 문구 없음"})

    if a.data:
        data = json.load(open(a.data, encoding="utf-8"))
        top = sorted(data.get("theme_stats") or [], key=lambda t: t.get("avg", 0), reverse=True)[:5]
        if top and all(t.get("avg", 0) < 0 for t in top):
            problems.append({"code": "T_THEME_ALL_DOWN", "msg": "상위 테마 5개가 모두 하락 — 5-1 제목 조정 여부를 사용자에게 확인"})

    errors = [p for p in problems if p["code"].startswith("P_")]
    res = {"result": "fail" if errors else "pass", "pdf": a.pdf, "problems": problems, "info": info}
    out = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out + "\n")
    print(out)
    sys.exit(0 if res["result"] == "pass" else 1)


if __name__ == "__main__":
    main()
