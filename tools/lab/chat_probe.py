# يرسل حمولة المتصفح الحقيقية إلى /api/chat الحي من مشغّل GitHub ويطبع الحالة والنص؛ لتشخيص أعطال الدردشة العامة (بيئتي لا تصل إلى النطاق).
import json, os, urllib.request, urllib.error, time
base = os.environ.get('BASE', 'https://dhad-lang-beta.vercel.app')
body = open(os.path.join(os.path.dirname(__file__), 'chat_payload.json'), 'rb').read()
for i in range(3):
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=body, headers={'content-type': 'application/json'}), timeout=60)
        print('نتيجة الدردشة', r.status, round(time.time() - t, 1), 's', repr(r.read().decode()[:200]))
    except urllib.error.HTTPError as e: print('نتيجة الدردشة', e.code, repr(e.read().decode()[:300]))
    except Exception as e: print('نتيجة الدردشة خطأ', type(e).__name__, e)
    time.sleep(4)
print(json.dumps(json.load(urllib.request.urlopen(base + '/api/chat?check=1', timeout=60)), ensure_ascii=False))
