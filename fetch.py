import json, os, sys, datetime, urllib.request
from html.parser import HTMLParser

class T(HTMLParser):
    def __init__(s):
        super().__init__(); s.rows=[]; s.cell=None
    def handle_starttag(s,t,a):
        if t=='tr': s.rows.append([])
        elif t in('td','th'): s.cell=''
    def handle_data(s,d):
        if s.cell is not None: s.cell+=d
    def handle_endtag(s,t):
        if t in('td','th') and s.cell is not None and s.rows: s.rows[-1].append(s.cell.strip()); s.cell=None

def num(x):
    try: return float(x.replace(',',''))
    except ValueError: return 0

def parse(html):
    p=T(); p.feed(html)
    i=next(n for n,r in enumerate(p.rows) if 'SYMBOL' in [c.upper() for c in r])
    head=[c.upper() for c in p.rows[i]]
    s,h,l,c,v=[head.index(k) for k in('SYMBOL','HIGH','LOW','CURRENT','VOLUME')]
    out={}
    for r in p.rows[i+1:]:
        if len(r)<len(head): continue
        row=[num(r[h]),num(r[l]),num(r[c]),num(r[v])]
        if r[s] and all(x>0 for x in row[:3]): out[r[s].split()[0].upper()]=row
    return out

if __name__=='__main__':
    req=urllib.request.Request('https://dps.psx.com.pk/market-watch',headers={'User-Agent':'Mozilla/5.0'})
    day=parse(urllib.request.urlopen(req,timeout=60).read().decode('utf-8','replace'))
    if len(day)<100: sys.exit('Only %d rows: PSX page incomplete or changed' % len(day))
    f='data/psx_daily.json'
    db=json.load(open(f)) if os.path.exists(f) else {}
    if db and db[max(db)]==day: sys.exit(0)  # holiday: same as last session
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))
    # a delayed run after midnight belongs to the previous day
    db[(now-datetime.timedelta(hours=9)).date().isoformat()]=day
    db={d:db[d] for d in sorted(db)[-60:]}
    json.dump(db,open(f,'w'),separators=(',',':'))
    print('saved',len(day))
