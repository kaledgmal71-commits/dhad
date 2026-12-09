# فحص حقيقي لاستدعاء الأدوات عبر /api/chat: جولة أولى يجب أن تطلب أداة ويكيبيديا، وجولة ثانية بنتيجتها يجب أن تجيب نصًّا.
import json, os, urllib.request, urllib.error, time
base = open(os.path.join(os.path.dirname(__file__), 'probe_base.txt')).read().strip()
tools = [{"name": "wikipedia", "description": "بحث في ويكيبيديا يعيد مقدمات المقالات المطابقة", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "عبارة البحث"}}, "required": ["query"]}},
         {"name": "files_list", "description": "يعرض أسماء الملفات المربوطة"}]
def post(body):
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=json.dumps(body).encode(), headers={'content-type': 'application/json'}), timeout=60)
        return r.status, r.read().decode(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:300], round(time.time() - t, 1)
    except Exception as e: return 0, repr(e), 0
sysm = {"role": "system", "content": "أنت مساعد. لديك أدوات؛ استعملها حين تحتاج معلومة محدّثة أو من مصدر. اذكر المصدر."}
q = {"role": "user", "content": "من هو الخوارزمي؟ ابحث في ويكيبيديا قبل الجواب."}
for i in range(2):
    s, out, dt = post({"messages": [sysm, q], "tools": tools})
    print('الجولة١', s, dt, 's', repr(out[:300]))
calls = None
if '\u0001' in out:
    calls = json.loads(out.split('\u0001')[1]); print('طلبات الأدوات', calls)
if calls:
    msgs = [sysm, q, {"role": "assistant", "content": "", "calls": calls}, {"role": "tool", "name": calls[0]["name"], "content": "[ويكيبيديا/الخوارزمي]\nمحمد بن موسى الخوارزمي عالم رياضيات وفلك وجغرافيا من القرن التاسع الميلادي، ويُنسب إليه علم الجبر."}]
    s, out2, dt = post({"messages": msgs, "tools": tools})
    print('الجولة٢', s, dt, 's', repr(out2[:400]))
else:
    print('لم يُطلب أي أداة في الجولة الأولى')
# رفض الأدوات المعرَّفة تعريفًا خاطئًا لا يجب أن يكسر الوسيط
s, out3, dt = post({"messages": [sysm, q]})
print('بلا أدوات', s, dt, 's', repr(out3[:120]))
