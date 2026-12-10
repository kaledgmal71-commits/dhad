# فحص حقيقي للأدوات المتخصصة على الموقع الحي: ١١ أداة (حدّ الوسيط ١٢)، والسؤال يجب أن يستدعي quran_lookup ثم يجيب بنصها.
import json, os, urllib.request, urllib.error, time
base = open(os.path.join(os.path.dirname(__file__), 'probe_base.txt')).read().strip()
def T(n, d, p=None):
    t = {"name": n, "description": d}
    if p: t["parameters"] = {"type": "object", "properties": {p: {"type": "string"}}, "required": [p]}
    return t
tools = [T("quran_lookup", "نص آية من المصحف حرفيًا بمرجعها أو بإكمال بدايتها. لا تنقل آية من الذاكرة.", "query"), T("diacritize", "تشكيل نص عربي", "text"), T("fiqh_search", "بحث في كتب الفقه الشافعي", "query"), T("morph_analyze", "تحليل صرفي لكلمة مشكولة", "word"), T("library_search", "بحث حرفي في مكتبة النصوص", "query"), T("wikipedia", "للاستئناس فقط", "query"), T("github_files", "ملفات", "query"), T("github_read", "قراءة", "path"), T("files_list", "ملفات مربوطة"), T("files_read", "قراءة ملف", "name"), T("extra_tool", "أداة إضافية", "q")]
def post(b):
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=json.dumps(b).encode(), headers={'content-type': 'application/json'}), timeout=60)
        return r.status, r.read().decode(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:300], round(time.time() - t, 1)
sysm = {"role": "system", "content": "أنت مساعد. للتشكيل والفقه والصرف والمصحف أدوات هي المرجع: استعملها ولا تجب من ذاكرتك."}
q = {"role": "user", "content": "اكتب لي نص سورة الإخلاص الآية الأولى حرفيًا."}
s, out, dt = post({"messages": [sysm, q], "tools": tools}); print('جولة١', s, dt, repr(out[:260]))
if '\u0001' in out:
    calls = json.loads(out.split('\u0001')[1]); print('طلب', calls)
    msgs = [sysm, q, {"role": "assistant", "content": "", "calls": calls}, {"role": "tool", "name": calls[0]["name"], "content": "قُلْ هُوَ اللَّهُ أَحَدٌ (الإخلاص ١)"}]
    s, o2, dt = post({"messages": msgs, "tools": tools}); print('جولة٢', s, dt, repr(o2[:300]))
else: print('لم يطلب أداة')
