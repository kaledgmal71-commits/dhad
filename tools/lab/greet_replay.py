# يعيد إرسال طلب «مرحبا» الحقيقي كما يرسله المتصفح، ٢٤ مرة متفرقة، ويسجّل الحالة والزمن وأول ما يعود
import json, os, time, urllib.request, urllib.error
d = os.path.dirname(__file__)
base = open(os.path.join(d, 'probe_base.txt')).read().strip()
body = open(os.path.join(d, 'greet_body.json'), 'rb').read()
ok = 0
for i in range(24):
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=body, headers={'content-type': 'application/json'}), timeout=60)
        raw = r.read().decode('utf-8', 'replace'); st = r.status
    except urllib.error.HTTPError as e: st = e.code; raw = e.read().decode('utf-8', 'replace')
    except Exception as e: st = 'EXC'; raw = repr(e)
    dt = round(time.time() - t, 1)
    good = st == 200 and raw.strip() != ''
    ok += good
    print(i, st, dt, 'OK' if good else 'FAIL', repr(raw[:160]), flush=True)
    time.sleep(5)
print('نجح', ok, 'من 24')
