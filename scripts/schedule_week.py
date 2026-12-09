"""7절 「주요 증시 일정」 데이터 생성 (미국·국내). 네트워크 접속 없이 계산한다.

- 미국 발표: data/calendar_2026_us.csv (BLS 2026 발표 일정, 미국 동부 08:30 기준)
- 미국 쿼드러플 위칭: 3·6·9·12월 셋째 금요일 (미국 휴장이면 앞 영업일), 장 마감(16:00 ET) 기준
- 미국 주간 신규 실업수당 청구건수: 매주 목요일 08:30 ET (규칙 계산)
- 국내 코스피200 선물·옵션 동시만기: 3·6·9·12월 둘째 목요일 (규칙 계산, 거래소 공지는 재확인하지 않음)

기간: 작성일 당일부터 8일 뒤까지 (작성일 이후 일정).
표시 기준은 한국 시간(KST). 미국 발표 시각은 서머타임에 따라 KST가 바뀌므로 날짜별로 계산한다.
"""
import csv
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

_HERE = os.path.dirname(os.path.abspath(__file__))
CAL_PATH = os.path.join(_HERE, '..', 'data', 'calendar_2026_us.csv')
ET = ZoneInfo('America/New_York')
KST = ZoneInfo('Asia/Seoul')
DOW = ['월', '화', '수', '목', '금', '토', '일']
# 미국 증시 휴장일 (만기일 이동용, 2026년)
US_HOLIDAYS = {date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7), date(2026, 11, 26), date(2026, 12, 25)}
DAYS_AHEAD = 8

WATCH = {
    '소비자물가지수(CPI)': '물가 흐름 확인. 예상과 다르면 금리 기대 변화 가능.',
    '생산자물가지수(PPI)': '도매 물가 흐름. CPI 해석에 함께 쓰임.',
    '수입·수출물가지수': '수입·수출 물가 흐름 참고 지표.',
    '고용보고서(Employment Situation)': '고용 흐름 확인. 금리 기대와 직결.',
    '정기 옵션 만기': '만기 전후 변동성 확대 가능성. 지수 선물·옵션 거래 집중.',
    '코스피200 선물·옵션 동시만기': '만기일 수급과 지수 변동성 확대 가능성. 프로그램 매매 영향.',
    '주간 신규 실업수당 청구건수': '고용 둔화 신호 여부. 주간 추세 변화를 본다.',
}


def _third_friday(y, m):
    first = date(y, m, 1)
    return first + timedelta(days=(4 - first.weekday()) % 7 + 14)


def _second_thursday(y, m):
    first = date(y, m, 1)
    return first + timedelta(days=(3 - first.weekday()) % 7 + 7)


def _prev_trading_day(d):
    d = d - timedelta(days=1)
    while d.weekday() >= 5 or d in US_HOLIDAYS:
        d -= timedelta(days=1)
    return d


def _fmt_kst(dt_et):
    k = dt_et.astimezone(KST)
    return k, f'{k.month:02d}/{k.day:02d} ({DOW[k.weekday()]})', f'{k:%H:%M}'


def _row(dt_et, country, item, detail, status, status_kind, source, time_note=''):
    k, day, hm = _fmt_kst(dt_et)
    return {
        'k': k, 'day': day, 'time': hm, 'time_note': time_note,
        'country': country, 'item': item, 'detail': detail,
        'watch': WATCH.get(item, WATCH.get('정기 옵션 만기', '') if '옵션 만기' in item else ''), 'status': status, 'kind': status_kind, 'source': source,
    }


def build_schedule(write_date):
    """write_date: 'YYYYMMDD'. 작성일 ~ 8일 뒤까지의 일정을 날짜순으로 돌려준다."""
    start = datetime.strptime(write_date, '%Y%m%d').date()
    end = start + timedelta(days=DAYS_AHEAD)
    rows = []

    with open(CAL_PATH, encoding='utf-8') as f:
        for rec in csv.DictReader(f):
            d = datetime.strptime(rec['date_et'], '%Y-%m-%d').date()
            if not (start <= d <= end):
                continue
            hh, mm = map(int, rec['time_et'].split(':'))
            dt_et = datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)
            ref = datetime.strptime(rec['ref_month'], '%Y-%m').month
            rows.append(_row(dt_et, '미국', rec['item'], f"{ref}월 분 발표", '확인 · BLS 발표 일정', 'ok',
                             'BLS 발표 일정', '08:30 ET'))

    # 쿼드러플 위칭 (3·6·9·12월 셋째 금요일)
    for y in {start.year, end.year}:
        for m in (3, 6, 9, 12):
            wf = _third_friday(y, m)
            if wf in US_HOLIDAYS:
                wf = _prev_trading_day(wf)
            if start <= wf <= end:
                dt_et = datetime(wf.year, wf.month, wf.day, 16, 0, tzinfo=ET)
                rows.append(_row(dt_et, '미국', f'{m}월 정기 옵션 만기 (셋째 주 금요일)', '', '규칙 계산', 'calc',
                                 '셋째 금요일 규칙 계산', '장 마감 기준'))

    # 미국 주간 실업수당 청구건수 (매주 목요일)
    d = start
    while d <= end:
        if d.weekday() == 3 and d not in US_HOLIDAYS:
            dt_et = datetime(d.year, d.month, d.day, 8, 30, tzinfo=ET)
            rows.append(_row(dt_et, '미국', '주간 신규 실업수당 청구건수', '', '규칙 계산', 'calc',
                             '매주 목요일 규칙 계산', '08:30 ET'))
        d += timedelta(days=1)

    # 국내 코스피200 선물·옵션 동시만기 (3·6·9·12월 둘째 목요일)
    for y in {start.year, end.year}:
        for m in (3, 6, 9, 12):
            th = _second_thursday(y, m)
            if start <= th <= end:
                k = datetime(th.year, th.month, th.day, 15, 30, tzinfo=KST)
                rows.append({
                    'k': k, 'day': f'{th.month:02d}/{th.day:02d} ({DOW[th.weekday()]})',
                    'time': '', 'time_note': '장 마감 기준',
                    'country': '국내', 'item': '코스피200 선물·옵션 동시만기', 'detail': '',
                    'watch': WATCH['코스피200 선물·옵션 동시만기'], 'status': '규칙 계산 · 거래소 공지 확인 필요',
                    'kind': 'calc', 'source': '둘째 목요일 규칙 계산',
                })

    rows.sort(key=lambda r: r['k'])
    return rows, start, end
