import os
_HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_HERE, 'build_v3.py'), encoding='utf-8').read())

CSS = '''
@page { size: A4; margin: 14mm 12mm; }
body { font-family: "Apple SD Gothic Neo","Noto Sans KR",sans-serif; color:#18202c; font-size:10pt; line-height:1.55; margin:0; }
h1 { font-size:17pt; margin:0 0 4px; }
h2 { font-size:12pt; color:#17375c; margin:16px 0 6px; border-bottom:1px solid #dde2ea; padding-bottom:3px; page-break-after:avoid; break-after:avoid; }
h2 .secnum { font-size:17pt; font-weight:bold; }
h3 { font-size:10.5pt; color:#17375c; margin:12px 0 4px; page-break-after:avoid; break-after:avoid; }
.meta { color:#5d6878; font-size:9pt; margin-bottom:8px; }
.draft { background:#fff4dc; color:#7a5200; border:1px solid #dde2ea; padding:7px 10px; font-size:9pt; margin:8px 0; }
table { border-collapse:collapse; width:100%; margin:4px 0 6px; font-size:8.5pt; }
thead { display:table-header-group; }
tr { page-break-inside:avoid; break-inside:avoid; }
th, td { border-bottom:1px solid #dde2ea; padding:4px 5px; text-align:right; vertical-align:top; }
th { color:#5d6878; font-weight:normal; }
th { white-space:nowrap; }
td.c, th.c { text-align:center; }
.ind th:first-child, .ind td:first-child { padding-left:23.5pt; }
td.l, th.l { text-align:left; }
.tk { color:#5d6878; font-size:7.5pt; }
.up { color:#c8372d; } .down { color:#1f5fd1; }
.note { color:#5d6878; font-size:8.5pt; margin:2px 0 6px; }
ul { margin:3px 0; padding-left:1.2em; } li { margin-bottom:2px; }
.src li { font-size:8.5pt; word-break:break-all; }
.chart { margin:4px 0; page-break-inside:avoid; break-inside:avoid; }
.chart img { max-height:6.2cm; width:100%; object-fit:contain; }
.keep { page-break-inside:avoid; break-inside:avoid; }
.pbrk { border-top:1px dotted #d92d20; margin:14px 0 10px; position:relative; }
.pbrk span { position:absolute; right:0; top:-9px; background:#fff; color:#d92d20; font-size:8pt; padding:0 4px; }
@media print { .pbrk { display:none; } }
.disc { color:#5d6878; font-size:8.5pt; border-top:1px solid #dde2ea; padding-top:6px; margin-top:14px; }
.badge { display:inline-block; font-size:7.5pt; padding:0 4px; border-radius:2px; white-space:nowrap; }
.b-ok { background:#e6f4ea; color:#137333; } .b-calc { background:#e8eef7; color:#17375c; } .b-na { background:#f1f3f4; color:#5d6878; }
'''


def tbl(header_html, rows_html, widths=None):
    if widths:
        cols = ''.join(f'<col style="width:{w}pt">' for w in widths)
        return f'<table style="table-layout:fixed"><colgroup>{cols}</colgroup><thead><tr>{header_html}</tr></thead><tbody>{rows_html}</tbody></table>'
    return f'<table><thead><tr>{header_html}</tr></thead><tbody>{rows_html}</tbody></table>'

# 첨부(v30) 기준 열 너비(pt, 합계 528 = 33.8~561.8)
W_RANK_THEME = [52.8, 73.4, 79.35, 322.45]
W_STOCK = [42.7, 84.3, 62.5, 62.5, 62.5, 62.5, 62.5, 88.5]
W_STOCK_TH = [58.8, 74.3, 62.5, 59.1, 59.1, 59.1, 59.1, 96.4]
W_RANK_PCT = [33.45, 50.25, 53.55, 53.9, 45.6, 45.5, 47.5, 58.5, 40.7, 99.05]
W_RANK_TURN = [31.15, 49.4, 53.5, 51.75, 50.5, 51.2, 49.75, 56.2, 38.7, 96.65]
W_KR_WATCH = [52, 100, 50, 46, 44, 44, 44, 52, 48, 48]
W_REL = [52.8, 73.4, 401.8]  # 5-2 국내 연관 테마 표 (합계 528)


import json as _json, html as _html
def _fmt_md(d): return f'{d[4:6]}/{d[6:]}'
_NARR_KEY = os.environ.get('NARR_KEY') or DATE
_NARR_PATH = os.path.join(_HERE, '..', 'narrative', f'{_NARR_KEY}.json')
if not os.path.exists(_NARR_PATH):
    raise SystemExit(f'narrative 없음: {_NARR_PATH} -- 1절 원인 문구를 먼저 작성해야 발행한다')
_N = _json.load(open(_NARR_PATH, encoding='utf-8'))
import re as _re
_FACTOR1 = _re.compile(r'^((?:상승|하락) 요인) \d+:\s*')
def _li(x):
    m = _FACTOR1.match(x)
    if m:
        bg = '#c8372d' if m.group(1).startswith('상승') else '#1f5fd1'
        rest = x[m.end():]
        core, sep, tail = rest.partition(' (')
        body = f'<b>{_html.escape(core)}</b>' + (_html.escape(sep + tail) if sep else '')
        return f'<li><span style="background:{bg};color:#ffffff;font-weight:700;padding:0 4px;border-radius:2px">{_html.escape(m.group(1))}</span> {body}</li>'
    return f'<li>{_html.escape(x)}</li>'
def _ul(items):
    return '<ul>' + ''.join(_li(x) for x in items) + '</ul>'
US_HTML = _ul(_N['us'])
KR_HTML = _ul(_N['kr'])

# 7절 주요 증시 일정 (작성일 ~ 8일 뒤, 미국·국내). 데이터는 schedule_week.py가 계산한다.
import sys as _sys
_sys.path.insert(0, _HERE)
from schedule_week import build_schedule as _build_schedule
_SCHED_BADGE = {'ok': 'b-ok', 'calc': 'b-calc', 'na': 'b-na'}
def _sched_html(write_date):
    rows, s, e = _build_schedule(write_date)
    head = ('<th class="l">구분</th><th class="l">일자</th><th class="l">시간 (KST)</th>'
            '<th class="l">일정·이벤트</th><th class="l">시장 관찰 포인트</th><th class="l">확인 상태</th>')
    body = []
    for r in rows:
        if r['time']:
            tcell = r['time'] + (f'<br><span class="tk">{_html.escape(r["time_note"])}</span>' if r['time_note'] else '')
        else:
            tcell = _html.escape(r['time_note'])
        item = f'<b>{_html.escape(r["item"])}</b>' + (f' <span class="tk">{_html.escape(r["detail"])}</span>' if r['detail'] else '')
        status = (f'<span class="badge {_SCHED_BADGE[r["kind"]]}">{_html.escape(r["status"])}</span>'
                  f'<br><span class="tk">{_html.escape(r["source"])}</span>')
        body.append(f'<tr><td class="l">{_html.escape(r["country"])}</td><td class="l">{r["day"]}</td>'
                    f'<td class="l">{tcell}</td><td class="l">{item}</td>'
                    f'<td class="l">{_html.escape(r["watch"])}</td><td class="l">{status}</td></tr>')
    if not body:
        body.append('<tr><td class="l" colspan="6">해당 기간 발표·만기 일정 없음</td></tr>')
    note = (f'<p class="note">작성일 당일부터 8일 뒤까지({s:%m/%d} ~ {e:%m/%d})의 미국·국내 발표·만기 일정을 날짜순으로 정리했습니다. '
            f'국내 일정은 한국 시간, 미국 발표는 한국 시간과 미국 동부 시간(ET)을 함께 적었습니다. '
            f'확인 상태 기준: 확인 = 공식 발표 일정에서 날짜를 확인함 · 규칙 계산 = 셋째 금요일·둘째 목요일 등 규칙으로 계산함(거래소 공지는 재확인하지 않음). '
            f'날짜가 확인되지 않은 항목은 넣지 않았습니다.</p>')
    return note + tbl(head, ''.join(body), [44, 58, 62, 150, 140, 74])
SCHED_HTML = _sched_html(WRITE_DATE)

BODY = f'''
<h1>증시추세분석 ({WRITE_DATE})</h1>
<p class="meta">작성 {WRITE_DATE[4:6]}/{WRITE_DATE[6:]} · 기준: 미국 {DATE_SLASH} 정규장 마감 · 한국 {DATE_SLASH} 마감</p>
<div class="keep">
<h2><span class="secnum">&nbsp;1&nbsp;</span>. 증시 추세 요약</h2>
<h3>1-1. 미국 증시 추세 요약</h3>
{US_HTML}
<h3>1-2. 국내 증시 추세 요약</h3>
{KR_HTML}
<h2><span class="secnum">&nbsp;2&nbsp;</span>. 주요 경제 지표</h2>
<div class="ind">{eco_tbl}</div>
<p class="note">WTI는 현물이 아닌 선물 가격입니다. 국채 10년물은 금리(%) 값 그대로이며, 등락은 %p입니다.</p>
</div>

<div class="pbrk"><span>2쪽</span></div>
<div style="page-break-before:always; break-before:page;">
<h2><span class="secnum">&nbsp;3&nbsp;</span>. 미국 지수 추세</h2>
<p class="note">지수 값은 현물 종가입니다. 지수 선물 시세는 이번 실행에서 조회하지 못했습니다.</p>
<h3>3-1. 미국 업종 지수</h3>
<div class="ind">{us_idx_tbl}</div>
</div>
<div>
<h3>3-2. 미국 업종 차트 (일봉, 최근 100거래일)</h3>
<h3>3-2-1. S&amp;P 500</h3>
<div class="chart">{img("SPX")}</div>
<h3>3-2-2. 나스닥 종합</h3>
<div class="chart">{img("IXIC")}</div>
<p class="note">차트는 Yahoo Finance 일봉으로 직접 그렸습니다. 영웅문 0633 차트(#지도+S&amp;P 500(일), #지도+나스닥 100(일))는 맥에서 조회할 수 없어 사용하지 않았습니다.</p>
</div>

<div class="pbrk"><span>3쪽</span></div>
<div style="page-break-before:always; break-before:page;">
<h2><span class="secnum">&nbsp;4&nbsp;</span>. 국내 지수 추세</h2>
<p class="note">지수 값은 현물 종가입니다. 지수 선물 시세는 pykrx가 지원하지 않아 확인 불가입니다.</p>
<h3>4-1. 국내 업종 지수</h3>
<div class="ind">{kr_idx_tbl}</div>
<h3>4-2. 국내 증시 수급 (순매수 거래대금, 억원, KRX 공식)</h3>
<div class="ind">{flow_tbl}</div>
<h3>4-3. 국내 지수 차트 (일봉, 최근 100거래일)</h3>
<h3>4-3-1. 코스피</h3>
<div class="chart">{img("KS11")}</div>
<h3>4-3-2. 코스닥</h3>
<div class="chart">{img("KQ11")}</div>
</div>

<div class="keep">
<h2><span class="secnum">&nbsp;5&nbsp;</span>. 미국 주요 관심 종목</h2>
<h3>5-1. 미국 등락률 상위 테마 (5개, 관련 종목 5개)</h3>
<p class="note">테마 평균 등락률은 테마에 속한 관심 종목의 단순 평균입니다.</p>
{tbl('<th class="c">순위</th><th class="l">테마</th><th class="l">평균 등락률</th><th class="l">관련 종목 (상위 5)</th>', us_theme_tbl, W_RANK_THEME)}
<h3>5-2. 국내 연관 테마 및 종목</h3>
<p class="note">미국 5-1 상위 5개 테마와 같은 테마·같은 순위로 맞췄습니다. 등락률은 {DATE_SLASH} KRX 마감 기준 전일 종가 대비입니다. 값이 없는 종목은 "등락률 미집계"로 표기했습니다.</p>
{tbl('<th class="c">순위</th><th class="l">테마</th><th class="l">관련 종목</th>', kr_rel_tbl, W_REL)}
<h3>5-3. 미국 상승률 상위 종목 (관심 종목 내 상위 10)</h3>
<p class="note">전체 시장 순위는 무료 자료로 받을 수 없어 관심 종목 안에서 계산했습니다.</p>
{tbl('<th class="c">순위</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>추정 거래대금(백만$)</th>', us_pct_tbl, W_STOCK)}
<h3>5-4. 미국 거래대금 상위 종목 (관심 종목 내 상위 10)</h3>
<p class="note">거래대금은 종가×거래량으로 계산한 추정치입니다.</p>
{tbl('<th class="c">순위</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>추정 거래대금(백만$)</th>', us_turn_tbl, W_STOCK)}
</div>
<h3>5-5. 미국 주요 관심 종목</h3>
{tbl('<th class="l">테마</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>추정 거래대금(백만$)</th>', us_watch_tbl, W_STOCK_TH)}
<p class="note">정정: SK하이닉스(ADM)는 미국 상장 종목이 아니므로 국내 목록(6-4)에 넣었습니다. SNR(뉴스케일)은 티커가 SMR이어서 SMR로 표기했습니다. ABRA(지브라테크놀로지스)는 데이터가 없어 제외했습니다. SPCX(스페이스X)는 데이터가 조회되지만 상장 여부를 한 번 더 확인해야 합니다. TSMC는 티커 TSM으로 표기했습니다.</p>

<div class="keep">
<h2><span class="secnum">&nbsp;6&nbsp;</span>. 국내 주요 관심 종목</h2>
<h3>6-1. 국내 상승률 상위 테마 (5개, 관련 종목 5개)</h3>
<p class="note">테마 평균 등락률은 테마에 속한 관심 종목의 단순 평균입니다.</p>
{tbl('<th class="c">순위</th><th class="l">테마</th><th class="l">평균 등락률</th><th class="l">관련 종목 (상위 5)</th>', kr_theme_tbl, W_RANK_THEME)}
<h3>6-2. 국내 상승률 상위 종목 (전 종목, 거래대금 10억원 이상)</h3>
<p class="note">거래대금이 너무 작은 종목의 급등을 빼기 위해 10억원 이상 조건을 두었습니다. 외국인·기관 순매수는 투자자별 순매수 거래대금(억원)입니다.</p>
{tbl('<th class="c">순위</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>거래대금(억)</th><th>외국인 순매수(억)</th><th>기관 순매수(억)</th>', kr_pct_tbl, W_RANK_PCT)}
<h3>6-3. 국내 거래대금 상위 종목 (전 종목)</h3>
{tbl('<th class="c">순위</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>거래대금(억)</th><th>외국인 순매수(억)</th><th>기관 순매수(억)</th>', kr_turn_tbl, W_RANK_TURN)}
</div>
<h3>6-4. 국내 주요 관심 종목</h3>
{tbl('<th class="l">테마</th><th class="l">종목명</th><th>현재가</th><th>등락률</th><th>고가</th><th>시가</th><th>저가</th><th>거래대금(억)</th><th>외국인 순매수(억)</th><th>기관 순매수(억)</th>', kr_watch_tbl, W_KR_WATCH)}
<p class="note">정정: "레이보우로보틱스"는 "레인보우로보틱스", "알테오진"은 "알테오젠", "지투바이오"는 KRX 등록명 "지투지바이오"(456160)로 표기했습니다. 스피어(347700)는 코스닥 등록명 그대로입니다.</p>

<div class="keep">
<h2><span class="secnum">&nbsp;7&nbsp;</span>. 주요 증시 일정 (미국·국내)</h2>
{SCHED_HTML}
</div>

<div class="keep">
<h2><span class="secnum">&nbsp;8&nbsp;</span>. 보고서 작성 출처</h2>
<ul class="src">
<li>미국 노동부(BLS) 2026년 발표 일정 (12월 목록 수정일 2026-12-07): <a href="https://www.bls.gov/schedule/2026/home.htm">bls.gov/schedule/2026/home.htm</a></li>
<li>한국거래소 정보데이터시스템 (지수, 투자자별 수급, 전 종목 시세, 순매수, 관심 종목): <a href="http://data.krx.co.kr">data.krx.co.kr</a>, 조회 도구 pykrx 1.2.9</li>
<li>Yahoo Finance (미국 지수, 경제지표, 미국 관심 종목, 차트): <a href="https://finance.yahoo.com">finance.yahoo.com</a></li>
<li>키움증권 REST API (국내 지수 코스피·코스닥 시세·차트, ka20006): KRX 공식 마감치와 일치 확인</li>
<li>1절 원인 기사: 기준일 기사 확인 결과와 매체 표기는 1절 원인 문구의 괄호에 적었음. 확인하지 못한 요인은 "출처 미확보"로 표기함.</li>
<li>선물 시세·수급: 미확인 (pykrx 미지원)</li>
</ul>
<p class="note">국내 수급·상위 종목·관심 종목은 KRX 정보데이터시스템(pykrx) 공식 자료입니다. 미국 지수·경제지표·관심 종목은 Yahoo Finance 한 곳 값입니다. 1절 원인 문구는 기사 확인 결과에 따라 작성했고, 확인하지 못한 요인은 "출처 미확보"로 표기했습니다. WTI·원/달러는 24시간 거래되는 상품이라 조회 시점에 따라 같은 날짜라도 종가가 조금씩 달라질 수 있습니다.</p>
</div>

<p class="disc">본 보고서는 공개 정보를 요약한 것이며 투자 권유가 아닙니다. 투자 판단과 책임은 본인에게 있습니다.</p>
'''

HTML = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>증시추세분석 ({WRITE_DATE})</title>
<style>{CSS}</style></head><body>{BODY}</body></html>'''

open(OUT_HTML, 'w', encoding='utf-8').write(HTML)
print('written', OUT_HTML, len(HTML))
print('theme us:', [(t['theme'], round(t['avg'], 2)) for t in RD['theme_stats']][:3])
print('theme kr:', [(t['theme'], round(t['avg'], 2)) for t in kr_theme_stats][:5])
print('missing KR codes:', [n for n in KR_CODE if n not in K.index.map(lambda c: KR_CODE.get(n)).tolist()][:3])
