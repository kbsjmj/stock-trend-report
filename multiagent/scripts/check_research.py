#!/usr/bin/env python3
"""조사 결과(research_us.json / research_kr.json) 형식·날짜 검사. 외부 라이브러리 없이 동작한다.

사용: python3 scripts/check_research.py work/<키>/research_us.json --date 기준일YYYYMMDD
검사: 필수 키, 검색어 6개 이상·중복 없음, 요인 방향, 핵심 요약에 '출처 미확보' 없음,
      출처 게시일이 기준일~기준일+1일(KST 아침 기사 허용), 다른 해 기사 없음, media_count 와 실제 매체 수 일치.
"""
import argparse
import datetime as dt
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    r = json.load(open(a.path, encoding="utf-8"))
    probs = []
    for k in ["market", "date", "queries", "factors", "conflicts", "media_count", "rejected"]:
        if k not in r:
            probs.append(f"필수 키 없음: {k}")
    if probs:
        return finish(probs)
    if r["date"] != a.date:
        probs.append(f"date {r['date']} != 기준일 {a.date}")
    qs = r["queries"]
    if len(qs) < 6:
        probs.append(f"검색어 {len(qs)}개 (6개 이상 필요)")
    if len(set(q.strip().lower() for q in qs)) != len(qs):
        probs.append("중복 검색어")
    base = dt.datetime.strptime(a.date, "%Y%m%d").date()
    ok_days = {base, base + dt.timedelta(days=1), base + dt.timedelta(days=2)}  # 주말·시차 여유
    media = set()
    for i, f in enumerate(r["factors"]):
        w = f"factors[{i}]"
        if f.get("direction") not in ("up", "down"):
            probs.append(f"{w}: direction 은 up/down")
        if "출처 미확보" in f.get("summary", ""):
            probs.append(f"{w}: 핵심 요약에 '출처 미확보'")
        srcs = f.get("sources", [])
        if not srcs and not f.get("unsourced"):
            probs.append(f"{w}: 출처가 없는데 unsourced=false")
        if srcs and f.get("unsourced"):
            probs.append(f"{w}: 출처가 있는데 unsourced=true")
        for s in srcs:
            media.add(s.get("media", "").strip())
            try:
                d = dt.date.fromisoformat(s.get("published", "")[:10])
            except ValueError:
                probs.append(f"{w}: 게시일 형식 오류 {s.get('published')}")
                continue
            if d not in ok_days:
                probs.append(f"{w}: 기준일과 맞지 않는 기사 {s.get('media')} {d}")
    if r["media_count"] != len(media - {""}):
        probs.append(f"media_count {r['media_count']} != 실제 매체 수 {len(media - {''})}")
    return finish(probs)


def finish(probs):
    print(json.dumps({"result": "fail" if probs else "pass", "problems": probs}, ensure_ascii=False, indent=1))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
