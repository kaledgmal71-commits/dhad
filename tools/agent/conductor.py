# منسّق نواة الدائم: يعمل وحده بجدولة GitHub بلا جلسة ولا مستخدم. أدواره (وكلاء بمهام منفصلة على نموذج نواة):
#   المخطِّط  : يقترح مراسي الكود للمهام التي بلا مراسٍ (فتصير قابلة للتنفيذ الآلي) بعد أن يتحقق من وجودها فعلًا.
#   المنفِّذ  : tools/agent/selfdev.py، مهمة بمهمة (التعديل ثم البناء ثم قياس المطابقة ثم الاختبارات).
#   المراجِع  : وكيل آخر بتعليمات مختلفة يراجع فرق كل فرع مقبول ويكتب حكمه.
# الناتج في فرع builder-results (status.json وSTATUS.md والسجلّات)، والمقبول يُدفع إلى فروع nawa-dev/* للمراجعة فقط، ولا كتابة في main.
# التبديل بين المزوّدين والمفاتيح يتولاه الوسيط (/api/agent): جيميناي وGroq بالتناوب، وسقوط أحدهما يحوّل إلى الآخر.
import json, os, re, subprocess, sys, time, datetime, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import agent
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
MAX_TASKS = int(os.environ.get('MAX_TASKS', '3'))
AD = os.path.join(OUT, 'agent')
def now(): return datetime.datetime.utcnow().isoformat() + 'Z'
def sh(cmd, t=3000):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t); return r.returncode, (r.stdout + r.stderr)[-4000:]
def jl(path, default):
    try: return json.load(open(path, encoding='utf-8'))
    except Exception: return default
EPOCH = '2026-12-28'   # يطابق selfdev.EPOCH: ما قبله استُنفد بلا دمج فلا يُحسب
def _log():
    try:
        for l in open(os.path.join(AD, 'selfdev-log.jsonl'), encoding='utf-8'):
            try: yield json.loads(l)
            except Exception: continue
    except FileNotFoundError: return
def _rej():
    try: return set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rejected.json'), encoding='utf-8')))
    except Exception: return set()
def tries():
    n = {}
    for r in _log():
        if r.get('task') and (r.get('at') or '') >= EPOCH and (not str(r.get('result', '')).startswith('قُبل') or r.get('branch') in _rej()): n[r['task']] = n.get(r['task'], 0) + 1
    return n
def pending():
    return {r['task'] for r in _log() if r.get('task') and (r.get('at') or '') >= EPOCH and str(r.get('result', '')).startswith('قُبل') and r.get('branch') not in _rej()}
def health():
    # نداء حقيقي صغير لكل مزوّد عبر الوسيط العام؛ العطل يُسجَّل ولا يوقف المنسّق إن بقي مزوّد واحد سليم
    try:
        d = json.loads(urllib.request.urlopen(agent.BASE + '/api/chat?check=1', timeout=60).read())
    except urllib.error.HTTPError as e:
        try: d = json.loads(e.read())
        except Exception: d = {'ok': False}
    except Exception as e: d = {'ok': False, 'error': str(e)[:80]}
    return {'ok': bool(d.get('ok')), 'gemini': (d.get('gemini') or {}).get('ok'), 'groq': (d.get('groq') or {}).get('ok')}
def propose_anchors(q, want):
    # المخطِّط: مراسٍ مقترحة تُقبل فقط إن كان الملف ضمن نطاق المهمة والنمط يطابق سطرًا موجودًا فعلًا
    prop = jl(os.path.join(AD, 'anchors-proposed.json'), {}); n = 0
    for t in q['tasks']:
        if t.get('anchors') or t['id'] in prop or n >= want: continue
        files = [f for f in t['files'] if os.path.exists(f)]
        listing = {f: [l.strip()[:110] for l in open(f, encoding='utf-8').read().split('\n') if re.search(r'function |=>|addEventListener|querySelector', l)][:120] for f in files[:3]}
        txt, why = agent.ask('المهمة: %s\nالمطلوب: %s\nالأدلة: %s\nملفات المهمة وأسطر مرشّحة منها:\n%s\n\nاقترح من ١ إلى ٣ مراسٍ، كل مرساة [ملف، تعبير نمطي يطابق سطرًا موجودًا حرفيًا في هذا الملف تمرّ عنده الشيفرة التي ستتعدّل]. أعد JSON فقط: {"anchors":[["الملف","النمط"]]}' % (t['title'], t['how'], '؛ '.join(t['evidence']), json.dumps(listing, ensure_ascii=False)[:9000]),
                            'أنت مخطِّط يقرأ شيفرة موجودة ويختار نقاط تعديل دقيقة؛ لا تخترع أسماء.', json_out=True, tokens=1500)
        n += 1
        if not txt: continue
        try: cand = json.loads(txt)['anchors']
        except Exception: continue
        ok = []
        for f, rx in cand:
            try:
                if f in t['files'] and re.search(rx, open(f, encoding='utf-8').read()): ok.append([f, rx])
            except Exception: pass
        if ok: prop[t['id']] = ok
    os.makedirs(AD, exist_ok=True); json.dump(prop, open(os.path.join(AD, 'anchors-proposed.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return prop
def review(branch):
    sh('git fetch -q origin %s' % branch)
    c, diff = sh('git diff origin/main...origin/%s' % branch)
    txt, why = agent.ask('راجع هذا الفرق الذي كتبه وكيل آلي لواجهة نواة. أعد JSON فقط: {"verdict":"approve|revise","risks":["..."],"notes":"جملة أو اثنتان"}. افحص: هل يكسر وظيفة قائمة، هل يخترع دوالّ، هل يخالف ثوابت الواجهة (لا إعلان عن بحث ولا نصوص تشرح القواعد).\n\n' + diff[:14000],
                         'أنت مراجع شيفرة صارم ومستقل عن كاتبها.', json_out=True, tokens=900)
    try: rv = json.loads(txt)
    except Exception: rv = {'verdict': 'unknown', 'raw': (txt or why or '')[:200]}
    os.makedirs(os.path.join(AD, 'reviews'), exist_ok=True)
    json.dump(dict(rv, branch=branch, at=now()), open(os.path.join(AD, 'reviews', branch.replace('/', '_') + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return rv
def main():
    st = {'at': now(), 'health': health(), 'ran': [], 'reviews': []}
    if not (st['health']['gemini'] or st['health']['groq']):
        st['note'] = 'لا مزوّد سليم الآن (حصة أو عطل): لا مهام هذه الدورة، وتُستأنف في الدورة التالية'
    else:
        q = jl('tools/agent/queue.json', {'tasks': [], 'guard': []}); prop = propose_anchors(q, 2)
        for t in q['tasks']:
            if not t.get('anchors') and prop.get(t['id']): t['anchors'] = prop[t['id']]
        json.dump(q, open('/tmp/queue.merged.json', 'w', encoding='utf-8'), ensure_ascii=False)
        open_ids = {t['id'] for t in q['tasks']}; tr = tries(); wait = pending()
        ready = [t['id'] for t in q['tasks'] if t.get('anchors') and t['id'] not in wait and not (set(t['deps']) & open_ids) and tr.get(t['id'], 0) < 6 and not t.get('paused')][:MAX_TASKS]
        st['ready'] = ready
        for tid in ready:
            sh('git checkout -q -f main && git reset -q --hard origin/main')
            c, o = sh('QUEUE=/tmp/queue.merged.json TASK=%s python3 tools/agent/selfdev.py %s' % (tid, OUT), 3300)
            last = ''
            try: last = json.loads([l for l in o.strip().split('\n') if l.startswith('{')][-1])
            except Exception: last = {'task': tid, 'result': 'تعذّر قراءة النتيجة', 'raw': o[-200:]}
            st['ran'].append({'task': tid, 'result': last.get('result'), 'branch': last.get('branch'), 'why': (last.get('why') or '')[:200]})
            if last.get('branch'): st['reviews'].append({'branch': last['branch'], 'verdict': review(last['branch']).get('verdict')})
        sh('git checkout -q -f main')
    os.makedirs(AD, exist_ok=True)
    json.dump(st, open(os.path.join(AD, 'status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['# حالة منسّق نواة', '', 'آخر دورة: ' + st['at'], 'المزوّدون: جيميناي ' + ('سليم' if st['health']['gemini'] else 'متوقف') + ' · Groq ' + ('سليم' if st['health']['groq'] else 'متوقف'), '']
    for r in st['ran']: md.append('- %s: %s%s' % (r['task'], r['result'], (' → ' + r['branch']) if r.get('branch') else (' (' + r['why'] + ')' if r['why'] else '')))
    for r in st['reviews']: md.append('- مراجعة %s: %s' % (r['branch'], r['verdict']))
    if st.get('note'): md.append(st['note'])
    open(os.path.join(AD, 'STATUS.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print(json.dumps(st, ensure_ascii=False))
main()
