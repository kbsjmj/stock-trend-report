#!/usr/bin/env python3
"""원고(narrative) 기계 검사 — 검증 에이전트(4단계)가 먼저 실행하는 도구.

원본 저장소(stock-trend-report)는 읽기만 한다. 결과는 JSON으로 표준출력 또는 --out 파일에 쓴다.

사용:
  python3 scripts/check_narrative.py --narrative 원고.json --data report_data_기준일.json [--date 기준일] [--out 결과.json]
  python3 scripts/check_narrative.py --repo /경로/stock-trend-report --key 20261211      (저장소의 기존 원고 검사)

검사 항목 (코드 = 기계적으로 판정 가능한 것만)
  E_SCHEMA        {"us": [문자열...], "kr": [문자열...]} 형식
  E_HTML          HTML 태그 포함
  E_NUMBER        데이터 파일에 없는 숫자(반올림 자릿수 기준으로 비교)
  E_SIGN          숫자는 있으나 부호가 데이터와 반대
  E_FACTOR_FORM   "상승/하락 요인 N: 핵심 요약 (출처). 설명." 형식 위반
  E_SUMMARY_SRC   핵심 요약 안에 "출처 미확보"
  E_ENDING        "~다." 종결(고정 표기 제외) — 명사형 종결 규칙 위반
  W_DATE          "MM/DD" 표기가 기준일과 다름(전일 언급 또는 오래된 기사 — 검증 에이전트 판단)
  W_FACTOR_FORM   출처 괄호가 핵심 요약 뒤가 아니라 문장 끝에 있음
  W_ARTICLE_NUMBER ※ 항목 또는 조·억·%p 단위의 기사 수치(데이터 파일에 없음 — 검증 에이전트가 기사와 대조)
  W_NO_SOURCE     요인 출처가 "(출처 미확보 ...)" — 경고(발행은 가능, 검증 에이전트가 판단)
  W_NO_NOTE       ※ 항목 없음
판정: E_로 시작하는 문제가 하나라도 있으면 fail.
"""
import argparse
import json
import math
import os
import re
import sys

FIXED_PHRASES = ["원문 열람은 확인하지 못했다", "출처 미확보", "확인 불가", "미확인"]
TAG = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
FACTOR = re.compile(r"^(상승|하락) 요인 (\d+):\s*(.*)$")
# 숫자 토큰: 부호, 천단위 콤마, 소수
NUM = re.compile(r"(?<![\w.])([+-]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")
DATE_MD = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)")

# 숫자가 데이터 값이 아닌 문맥(이름, 횟수, 순번 등). 토큰 바로 뒤에 오는 글자로 판정한다.
COUNT_SUFFIX = re.compile(r"^\s*(선|곳|회|개|위|년|월|일|거래일|년물|쪽|번째|차|종목|명|건|주|분기|bp|배|시|분)")
NAME_PATTERNS = [
    re.compile(r"S&P\s*500"), re.compile(r"\d+년물"), re.compile(r"코스피\s*200"),
    re.compile(r"나스닥\s*100"), re.compile(r"러셀\s*2000"), re.compile(r"\d{4}년"),
    re.compile(r"요인 \d+:"), re.compile(r"\d+차"), re.compile(r"A4"), re.compile(r"[A-Za-z]+\d+[A-Za-z]*"),
]


def collect_numbers(obj, out):
    """데이터 JSON의 모든 숫자를 모은다(중첩 dict/list 포함)."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        if not (isinstance(obj, float) and math.isnan(obj)):
            out.append(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_numbers(v, out)


def derived_numbers(data):
    """원고에 자주 쓰는 파생값: 억원·조원 환산, 포인트 변화 절댓값 등."""
    out = []
    for v in list(_iter_rows(data)):
        for k in ("turnover_est",):
            if isinstance(v.get(k), (int, float)):
                out += [v[k] / 1e8, v[k] / 1e12]
    return out


def _iter_rows(data):
    for sec in ("index_rows", "eco_rows", "us_rows", "kr_rows"):
        for v in (data.get(sec) or {}).values():
            if isinstance(v, dict):
                yield v


def mask_names(text):
    """이름 속 숫자(S&P 500, 10년물 등)를 공백으로 가린다."""
    for p in NAME_PATTERNS:
        text = p.sub(lambda m: " " * len(m.group(0)), text)
    return text


def match_number(sign, intpart, frac, values):
    """토큰이 데이터 값과 맞는지. 반환: 'ok' | 'sign' | 'missing'"""
    s = intpart.replace(",", "") + ("." + frac if frac else "")
    tok = float(s)
    nd = len(frac) if frac else 0
    same_abs = []
    for v in values:
        if round(abs(v), nd) == round(tok, nd) or (nd == 0 and abs(abs(v) - tok) < 0.5 and abs(v) >= 1000):
            same_abs.append(v)
    if not same_abs:
        return "missing"
    if not sign:
        return "ok"
    want_neg = sign == "-"
    if any((v < 0) == want_neg for v in same_abs if v != 0) or any(v == 0 for v in same_abs):
        return "ok"
    return "sign"


def check_line(line, side, idx, values, date_md, problems):
    loc = f"{side}[{idx}]"
    if TAG.search(line):
        problems.append({"code": "E_HTML", "where": loc, "msg": "HTML 태그 포함"})

    # 날짜 표기
    for m in DATE_MD.finditer(line):
        md = f"{int(m.group(1))}/{int(m.group(2))}"
        if date_md and md != date_md:
            problems.append({"code": "W_DATE", "where": loc, "msg": f"날짜 {m.group(0)} 가 기준일 {date_md} 와 다름(전일 언급인지, 오래된 기사인지 검증 에이전트가 확인)"})

    # 요인 형식
    fm = FACTOR.match(line)
    if fm:
        rest = fm.group(3)
        core, sep, tail = rest.partition(" (")
        if not sep:
            problems.append({"code": "E_FACTOR_FORM", "where": loc, "msg": "괄호 출처 표기가 없음"})
        elif not re.match(r"^[^)]*\)\.\s*\S", tail) and re.search(r"\([^()]*\)\.?$", rest):
            problems.append({"code": "W_FACTOR_FORM", "where": loc,
                             "msg": "출처가 핵심 요약 뒤가 아니라 문장 끝에 있음(렌더링 시 설명 전체가 굵게 표시됨)"})
        else:
            src = tail.split(")", 1)[0]
            if "출처 미확보" in core:
                problems.append({"code": "E_SUMMARY_SRC", "where": loc, "msg": "핵심 요약에 '출처 미확보'가 들어감"})
            if not core.strip():
                problems.append({"code": "E_FACTOR_FORM", "where": loc, "msg": "핵심 요약이 비어 있음"})
            if not re.match(r"^[^)]*\)\.\s*\S", tail):
                problems.append({"code": "E_FACTOR_FORM", "where": loc, "msg": "'(출처). 설명.' 형식이 아님"})
            if "출처 미확보" in src:
                problems.append({"code": "W_NO_SOURCE", "where": loc, "msg": "출처 미확보 요인"})
    elif re.match(r"^(상승|하락)\s*요인", line):
        problems.append({"code": "E_FACTOR_FORM", "where": loc, "msg": "라벨 형식이 '상승/하락 요인 N:' 이 아님"})

    # 종결 어미: 문장 끝 "다." (고정 표기 제외)
    stripped = line
    for f in FIXED_PHRASES:
        stripped = stripped.replace(f, "")
    for sent in re.split(r"(?<=\.)\s+", stripped):
        s = sent.strip()
        if re.search(r"다\)?\.?$", s):
            problems.append({"code": "E_ENDING", "where": loc, "msg": f"'~다.' 종결: …{s[-20:]}"})

    # 숫자 (※ 항목은 매체별 수치 차이를 적는 자리라 경고로 낮춘다)
    is_note = line.lstrip().startswith("※")
    # 한국식 금액 "126만 8,000원" -> 1268000 으로 바꿔 비교한다
    def _man(m):
        v = int(m.group(1).replace(",", "")) * 10000 + (int(m.group(2).replace(",", "")) if m.group(2) else 0)
        return f"{v:,}원"
    line_n = re.sub(r"(\d[\d,]*)만\s?(\d[\d,]*)?원", _man, line)
    masked = mask_names(DATE_MD.sub(lambda m: " " * len(m.group(0)), line_n))
    for m in NUM.finditer(masked):
        after = masked[m.end():m.end() + 4]
        if COUNT_SUFFIX.match(after):
            continue
        whole = m.group(0)
        if not m.group(3) and "," not in m.group(2) and int(m.group(2)) <= 10 and not after.lstrip().startswith(("%", "포인트", "원", "달러")):
            continue  # 순번·작은 개수(1~10)
        if not m.group(3) and "," not in m.group(2) and re.fullmatch(r"(19|20)\d\d", m.group(2)):
            continue  # 연도
        r = match_number(m.group(1), m.group(2), m.group(3), values)
        in_range = masked[m.end():m.end() + 1] == "~" or masked[max(0, m.start() - 1):m.start()] == "~"
        article_unit = in_range or re.match(r"^\s*(조|억|%p|bp|만)", after) or re.match(r"^\s*조", masked[m.end():m.end() + 2])
        before = masked[max(0, m.start() - 14):m.start()]
        data_label = re.search(r"(데이터 파일|WTI|금리|원/달러|VIX|코스피|코스닥|S&P|나스닥|다우|반도체지수)[^()]*$", before)
        if r == "missing" and article_unit:
            problems.append({"code": "W_ARTICLE_NUMBER", "where": loc,
                             "msg": f"데이터 파일에 없는 숫자 {whole}(기사 수치로 보임: 출처 기사와 대조 필요)"})
        elif r == "missing" and is_note and not data_label:
            problems.append({"code": "W_ARTICLE_NUMBER", "where": loc,
                             "msg": f"데이터 파일에 없는 숫자 {whole}(기사 수치로 보임: 출처 기사와 대조 필요)"})
        elif r == "missing":
            problems.append({"code": "E_NUMBER", "where": loc, "msg": f"데이터에 없는 숫자 {whole}"})
        elif r == "sign":
            problems.append({"code": "E_SIGN", "where": loc, "msg": f"부호가 데이터와 반대 {whole}"})


def check(narr, data, date=""):
    problems = []
    if not isinstance(narr, dict) or set(narr.keys()) - {"us", "kr"} or not all(
        isinstance(narr.get(k), list) and all(isinstance(x, str) for x in narr.get(k)) for k in ("us", "kr")
    ):
        problems.append({"code": "E_SCHEMA", "where": "root", "msg": '{"us": [...], "kr": [...]} 형식이 아님'})
        return summarize(problems)
    values = []
    collect_numbers(data, values)
    values += derived_numbers(data)
    date_md = f"{int(date[4:6])}/{int(date[6:8])}" if date else ""
    for side in ("us", "kr"):
        lines = narr[side]
        if not any(x.startswith("※") for x in lines):
            problems.append({"code": "W_NO_NOTE", "where": side, "msg": "※ 항목 없음"})
        for i, line in enumerate(lines):
            check_line(line, side, i, values, date_md, problems)
    return summarize(problems)


def summarize(problems):
    errors = [p for p in problems if p["code"].startswith("E_")]
    return {"result": "fail" if errors else "pass", "errors": len(errors),
            "warnings": len(problems) - len(errors), "problems": problems}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--narrative")
    ap.add_argument("--data")
    ap.add_argument("--date", default="", help="기준일 YYYYMMDD (생략 시 data 파일명에서 추출)")
    ap.add_argument("--repo", help="원본 저장소 경로(읽기 전용)")
    ap.add_argument("--key", help="발행키 (예: 20261211, 20261204-w20261207)")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.repo and a.key:
        a.narrative = os.path.join(a.repo, "narrative", f"{a.key}.json")
        a.date = a.date or a.key[:8]
        a.data = os.path.join(a.repo, "data", f"report_data_{a.date}.json")
    if not (a.narrative and a.data):
        ap.error("--narrative 와 --data, 또는 --repo 와 --key 가 필요하다")
    if not a.date:
        m = re.search(r"(\d{8})", os.path.basename(a.data))
        a.date = m.group(1) if m else ""
    narr = json.load(open(a.narrative, encoding="utf-8"))
    data = json.load(open(a.data, encoding="utf-8"))
    res = check(narr, data, a.date)
    res.update({"narrative": a.narrative, "data": a.data, "date": a.date})
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    sys.exit(0 if res["result"] == "pass" else 1)


if __name__ == "__main__":
    main()
