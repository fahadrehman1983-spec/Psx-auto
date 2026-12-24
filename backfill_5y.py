# One-time job: builds data/psx_history_5y.json from PSX daily closing-rate PDFs.
import datetime, json, time, urllib.request
import fetch

now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5)))
hist, days, failed = {}, 0, []
for back in range(1830, 0, -1):
    day = now.date() - datetime.timedelta(days=back)
    if day.weekday() > 4:
        continue
    key = day.isoformat()
    try:
        req = urllib.request.Request(fetch.URL.format(key), headers={'User-Agent': 'Mozilla/5.0'})
        body = urllib.request.urlopen(req, timeout=60).read()
        if not body.startswith(b'%PDF'):
            raise ValueError('not a PDF')
        open('day.pdf', 'wb').write(body)
        rows = fetch.read_pdf('day.pdf')
        if len(rows) < 100:
            raise ValueError('only %d rows' % len(rows))
    except Exception as e:  # holidays have no file
        failed.append(key)
        print(key, 'skipped:', e)
        continue
    for sym, (hi, lo, close, vol) in rows.items():
        hist.setdefault(sym, []).append([key, close, vol, hi, lo])
    days += 1
    print(key, len(rows))
    time.sleep(1)

print('days saved', days, 'skipped', len(failed), 'symbols', len(hist))
if days < 150:
    raise SystemExit('Too few days downloaded; history not written')
json.dump(hist, open('data/psx_history_5y.json', 'w'), separators=(',', ':'))
