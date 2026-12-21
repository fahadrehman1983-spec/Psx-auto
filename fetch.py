import datetime, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request

URL = 'https://dps.psx.com.pk/download/closing_rates/{}.pdf'
F = 'data/psx_daily.json'
NUM = r'(-?[\d.]+|-)'
ROW = re.compile(r'^\s*([A-Z0-9]+)\s+(.+?)\s+(\d+)\s+' + r'\s+'.join([NUM] * 6) + r'\s*$')

def parse(text):
    out, sec = {}, ''
    for line in text.split('\n'):
        h = re.match(r'^\s*\*\*\*([^*]+)\*\*\*\s*$', line)
        if h:
            sec = h.group(1).strip()
            continue
        m = None if sec in ('FUTURE CONTRACTS', 'BONDS', 'STOCK INDEX FUTURE CONTRACTS') else ROW.match(line)
        if m:
            sym, _, vol, prev, opn, hi, lo, last, diff = m.groups()
            if hi != '-' and float(hi) > 0 and float(lo) > 0:
                out[sym] = [float(hi), float(lo), float(last), int(vol)]
    return out

def read_pdf(path):
    if not shutil.which('pdftotext'):
        subprocess.run('sudo apt-get update && sudo apt-get install -y poppler-utils', shell=True, check=True)
    return parse(subprocess.check_output(['pdftotext', '-layout', path, '-']).decode())

def main():
    db = json.load(open(F)) if os.path.exists(F) else {}
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))
    for back in range(10, -1, -1):  # also fills any day missed in the last 10
        day = now.date() - datetime.timedelta(days=back)
        key = day.isoformat()
        if key in db or day.weekday() > 4 or (back == 0 and now.hour < 17):
            continue
        req = urllib.request.Request(URL.format(key), headers={'User-Agent': 'Mozilla/5.0'})
        try:
            body = urllib.request.urlopen(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(key, 'no file')
                continue
            raise
        if not body.startswith(b'%PDF'):
            print(key, 'not a PDF')
            continue
        open('day.pdf', 'wb').write(body)
        rows = read_pdf('day.pdf')
        if len(rows) < 100:
            sys.exit('%s: only %d rows read' % (key, len(rows)))
        db[key] = rows
        print(key, 'saved', len(rows))
    if not db:
        sys.exit('No PSX file could be downloaded')
    db = {d: db[d] for d in sorted(db)[-60:]}
    json.dump(db, open(F, 'w'), separators=(',', ':'))

if __name__ == '__main__':
    main()
