#!/usr/bin/env python3
"""Read private Airbnb iCal and publish ONLY occupied date intervals."""
import os, re, json, urllib.request
from datetime import datetime, timezone
from pathlib import Path
url=os.environ.get('AIRBNB_ICAL_URL','').strip()
if not url.startswith('https://') or not url.lower().split('?')[0].endswith('.ics'):
    raise SystemExit('AIRBNB_ICAL_URL must be an HTTPS .ics URL')
request=urllib.request.Request(url,headers={'User-Agent':'LaSolanaCalendarSync/1.0','Accept':'text/calendar'})
with urllib.request.urlopen(request,timeout=25) as r:
    raw=r.read(5_000_000)
text=raw.decode('utf-8-sig',errors='replace')
if 'BEGIN:VCALENDAR' not in text or 'END:VCALENDAR' not in text:
    raise SystemExit('Airbnb did not return a valid iCalendar file')
# RFC 5545 folded lines
text=re.sub(r'\r?\n[ \t]', '', text)
intervals=[]
for event in re.findall(r'BEGIN:VEVENT(.*?)END:VEVENT',text,re.S):
    a=re.search(r'(?m)^DTSTART(?:;[^:]*)?:(\d{8})',event)
    b=re.search(r'(?m)^DTEND(?:;[^:]*)?:(\d{8})',event)
    if not a or not b:continue
    start=datetime.strptime(a.group(1),'%Y%m%d').date()
    end=datetime.strptime(b.group(1),'%Y%m%d').date() # exclusive end
    if end>start:intervals.append([start.isoformat(),end.isoformat()])
# Merge overlaps, never publish titles, descriptions, guest names or UID.
intervals.sort()
merged=[]
for a,b in intervals:
    if merged and a<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],b)
    else:merged.append([a,b])
payload={'updated_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),'blocked':merged}
Path('disponibilidad.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Published occupied intervals:',len(merged))
