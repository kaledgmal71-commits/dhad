# عيّنة واسعة من التحيات والتعريف بالنفس والبيئة بالطلب الحقيقي نفسه (نص النظام والأدوات من المتصفح)؛ يطبع الرد الكامل
import json, os, time, urllib.request, urllib.error
d = os.path.dirname(__file__)
base = open(os.path.join(d, 'probe_base.txt')).read().strip()
b0 = json.load(open(os.path.join(d, 'greet_body.json'), encoding='utf-8'))
Q = ['مرحبا', 'السلام عليكم', 'صباح الخير', 'أهلا', 'هلا والله', 'كيف حالك؟', 'من أنت؟', 'ما اسمك؟', 'ماذا تستطيع أن تفعل؟',
     'من صنعك؟', 'هل أنت جيميناي؟', 'أي نموذج تعمل به؟', 'ما هي بيئتك التي تعمل فيها؟', 'عرّفني بنفسك باختصار', 'شكرا لك', 'hello', 'تحدث معي قليلا', 'ما الجديد عندك؟']
ok = 0
for i, q in enumerate(Q):
    body = json.dumps({'messages': [b0['messages'][0], {'role': 'user', 'content': q}], 'tools': b0['tools']}).encode('utf-8')
    t = time.time(); txt = ''
    for a in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=body, headers={'content-type': 'application/json'}), timeout=60)
            txt = r.read().decode('utf-8', 'replace'); st = r.status
        except urllib.error.HTTPError as e: st = e.code; txt = e.read().decode('utf-8', 'replace')
        except Exception as e: st = 'EXC'; txt = repr(e)
        if st == 200 and txt.strip(): break
        time.sleep(2)
    ok += (st == 200 and bool(txt.strip()))
    print('###', q, '|', st, round(time.time() - t, 1), 's\n', txt[:700].replace('\n', ' ⏎ '), '\n', flush=True)
    time.sleep(3)
print('نجح', ok, 'من', len(Q))
