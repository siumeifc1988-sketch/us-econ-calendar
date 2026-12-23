import urllib.request, re
from bs4 import BeautifulSoup

headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
events=[]
dict_map={'Consumer Price Index':'CPI 物價指數','Producer Price Index':'PPI 生產者物價','Employment Situation':'非農就業 / 失業率','Real Earnings':'實際薪資收益','U.S. Import and Export Price Indexes':'進出口物價','Productivity and Costs':'生產力與成本','Occupational Employment and Wages':'職業薪資調查'}
desc_map={'CPI 物價指數':'美國消費者物價指數（CPI），衡量通膨核心指標。\\n詳情：https://www.bls.gov/cpi/','PPI 生產者物價':'美國生產者物價指數（PPI），反映生產端價格變動。\\n詳情：https://www.bls.gov/ppi/','非農就業 / 失業率':'非農就業人口變動、失業率及平均時薪，聯準會利率決策關鍵數據。\\n詳情：https://www.bls.gov/news.release/empsit.toc.htm','實際薪資收益':'考量通膨後的實質薪資成長。\\n詳情：https://www.bls.gov/news.release/realer.toc.htm','進出口物價':'美國進出口商品及服務價格變動。\\n詳情：https://www.bls.gov/mxp/','生產力與成本':'企業生產效率與單位勞工成本變動。\\n詳情：https://www.bls.gov/lpc/'}
# 只保留重要數據，其餘BLS雜項唔入日曆
try:
    req=urllib.request.Request('https://r.jina.ai/https://www.bls.gov/schedule/news_release/bls.ics',headers=headers)
    raw=urllib.request.urlopen(req,timeout=60).read().decode('utf-8')
    # jina會將每個VEVENT壓成一行，用欄位名拆返
    for chunk in re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT',raw,re.DOTALL):
        chunk=' '.join(chunk.split())
        def field(name):
            m=re.search(name+r'[:;](.*?)(?=\s(?:SEQUENCE|CLASS|UID|DTSTART|DTEND|DURATION|SUMMARY|DESCRIPTION|LOCATION|TRANSP|CATEGORIES|DTSTAMP)[:;]|$)',chunk)
            return m.group(1).strip() if m else ''
        summary=field('SUMMARY')
        title=next((zh for en,zh in dict_map.items() if en in summary),None)
        if not title: continue
        dt=re.search(r'DTSTART;TZID=([^:]+):(\d{8}T\d{6})',chunk)
        uid=field('UID')
        if not dt or not uid: continue
        desc=desc_map.get(title,title+' 數據發佈。')
        events.append(f"BEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20260101T000000Z\nDTSTART;TZID={dt.group(1)}:{dt.group(2)}\nDURATION:PT30M\nSUMMARY:{title}\nDESCRIPTION:{desc}\nEND:VEVENT")
    print('BLS events:',len(events))
except Exception as e:
    print('Error fetch BLS:',e)

month_lookup={'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
try:
    req=urllib.request.Request('https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm',headers=headers)
    soup=BeautifulSoup(urllib.request.urlopen(req,timeout=60).read().decode('utf-8'),'html.parser')
    n=0
    for panel in soup.find_all('div',class_='panel'):
        h=panel.find('h4')
        ym=re.search(r'20\d{2}',h.text) if h else None
        if not ym: continue
        year=int(ym.group(0))
        for row in panel.find_all('div',class_='fomc-meeting'):
            md=row.find('div',class_='fomc-meeting__month'); dd=row.find('div',class_='fomc-meeting__date')
            if not md or not dd: continue
            mm=re.search(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',md.text)
            days=re.findall(r'\d+',dd.text)
            if not mm or not days: continue
            m=month_lookup[mm.group(1)]; end=int(days[-1])
            title='FOMC 利率決策（含SEP/點陣圖）' if '*' in dd.text else 'FOMC 利率決策'
            # 決議日第二日美東14:00公佈
            events.append(f"BEGIN:VEVENT\nUID:fomc-{year}{m:02d}{end:02d}@us-econ-calendar\nDTSTAMP:20260101T000000Z\nDTSTART;TZID=America/New_York:{year}{m:02d}{end:02d}T140000\nDURATION:PT30M\nSUMMARY:{title}\nDESCRIPTION:聯準會貨幣政策會議決議公佈（美東14:00）。\\n詳情：https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm\nEND:VEVENT")
            n+=1
    print('FOMC events:',n)
except Exception as e:
    print('Error scraping FOMC:',e)

if len(events)<50:
    raise SystemExit('Too few events, keep old file')
vtz="""BEGIN:VTIMEZONE
TZID:America/New_York
BEGIN:DAYLIGHT
TZOFFSETFROM:-0500
TZOFFSETTO:-0400
TZNAME:EDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
TZNAME:EST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE
BEGIN:VTIMEZONE
TZID:US-Eastern
BEGIN:DAYLIGHT
TZOFFSETFROM:-0500
TZOFFSETTO:-0400
TZNAME:EDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
TZNAME:EST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE"""
out="BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//US Econ Calendar Chinese//EN\nCALSCALE:GREGORIAN\nX-WR-CALNAME:美聯儲與BLS經濟日曆\nX-WR-TIMEZONE:Asia/Hong_Kong\n"+vtz+"\n"+"\n".join(events)+"\nEND:VCALENDAR\n"
open('bls_zh.ics','w',encoding='utf-8').write(out)
print('Total:',len(events))
