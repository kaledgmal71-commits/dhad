# التطوير الذاتي لنواة: يأخذ أول مهمة جاهزة من الطابور (tools/agent/queue.json)، يقرأ المقاطع المعنيّة من الكود،
# يطلب من نموذج نواة تعديلات دقيقة، يطبّقها، ثم يتحقق: بنود المهمة تنجح، ولا يتراجع أي بند ناجح، وتنجح الاختبارات.
# الناجح يُدفع إلى فرع nawa-dev/* للمراجعة (لا يلمس main)، والفاشل يُسجَّل بسببه ويُستعاد الكود.
import json, os, re, subprocess, sys, time, datetime
sys.path.insert(0, os.path.dirname(__file__))
import agent
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
ENV = dict(os.environ, NODE_PATH=os.path.join(os.getcwd(), 'node_modules'))
TESTS = ['nawa-parity', 'nawa-tools', 'nawa-routing', 'nawa-chat-resilience', 'nawa-distinctive', 'nawa-chat-api']
def sh(cmd, t=900):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t, env=ENV); return r.returncode, (r.stdout + r.stderr)[-1500:]
def logline(rec):
    os.makedirs(os.path.join(OUT, 'agent'), exist_ok=True); rec['at'] = datetime.datetime.utcnow().isoformat() + 'Z'
    with open(os.path.join(OUT, 'agent', 'selfdev-log.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(json.dumps(rec, ensure_ascii=False))
def attempts():
    n = {}
    try:
        for l in open(os.path.join(OUT, 'agent', 'selfdev-log.jsonl'), encoding='utf-8'):
            r = json.loads(l)
            if r.get('task'): n[r['task']] = n.get(r['task'], 0) + 1
    except FileNotFoundError: pass
    return n
def excerpt(f, rx):
    L = open(f, encoding='utf-8').read().split('\n')
    for i, l in enumerate(L):
        if re.search(rx, l): return '\n'.join(L[max(0, i - 2):i + 3])[:6000]
    return None
def verify(task, guard):
    c, o = sh('node build.js >/dev/null && node site/pages.gen.js >/dev/null'); 
    if c: return False, 'البناء فشل: ' + o[-300:]
    c, o = sh('node tools/parity/run.js', 1500)
    rep = json.load(open(os.environ['PARITY_OUT'])); st = {i['id']: i['status'] for i in rep['items']}
    miss = [i for i in task['items'] if st.get(i) != 'pass']; reg = [i for i in guard if st.get(i) != 'pass']
    if miss: return False, 'بنود المهمة لم تنجح: ' + ','.join(miss)
    if reg: return False, 'تراجع بند ناجح: ' + ','.join(reg)
    for t in TESTS:
        c, o = sh('node tests/%s.test.js' % t, 600)
        if c: return False, 'فشل اختبار %s: %s' % (t, o[-250:])
    return True, 'نجحت بنود المهمة (%d) ولا تراجع في %d بندًا، وكل الاختبارات' % (len(task['items']), len(guard))
def main():
    q = json.load(open(os.environ.get('QUEUE', 'tools/agent/queue.json'), encoding='utf-8')); open_ids = {t['id'] for t in q['tasks']}; tries = attempts()
    want = os.environ.get('TASK')
    ready = [t for t in q['tasks'] if t.get('anchors') and not (set(t['deps']) & open_ids) and tries.get(t['id'], 0) < 3 and (not want or t['id'] == want)]
    if not ready: return logline({'task': None, 'result': 'لا مهمة جاهزة قابلة للتنفيذ الآلي (تبعيات مفتوحة أو بلا مراسٍ أو استُنفدت المحاولات)'})
    task = ready[0]; ctx = []
    for f, rx in task['anchors']:
        e = excerpt(f, rx)
        if e: ctx.append('### ' + f + '\n' + e)
    prompt = ('المهمة: %s\nالمطلوب: %s\nالأدلة على النقص:\n%s\n\nمقاطع من الكود الحالي (انسخ النص القديم منها حرفيًا):\n%s\n\n'
              'أعد JSON فقط بالشكل {"edits":[{"file":"المسار","old":"نص موجود حرفيًا مرة واحدة في الملف","new":"البديل"}]}. أقل تعديل ممكن، دون لمس غير المطلوب، ودون أي نص يعلن البحث في الويب أو المكتبة، والواجهة عربية.'
              % (task['title'], task['how'], '\n'.join(task['evidence']), '\n\n'.join(ctx)))
    txt, why = agent.ask(prompt, 'أنت مهندس واجهات ويب يعدّل كودًا موجودًا بدقة؛ لا تخترع دوالّ غير موجودة.', json_out=True, tokens=6000)
    if not txt: return logline({'task': task['id'], 'result': 'لا ردّ من النموذج', 'why': why})
    try: edits = json.loads(txt)['edits']
    except Exception as e: return logline({'task': task['id'], 'result': 'ردّ غير صالح', 'why': str(e)[:120], 'raw': txt[:300]})
    touched = set()
    for e in edits:
        f = e.get('file', ''); 
        if f not in task['files']: return logline({'task': task['id'], 'result': 'ملف خارج نطاق المهمة', 'file': f})
        s = open(f, encoding='utf-8').read()
        if s.count(e['old']) != 1: sh('git checkout -- .'); return logline({'task': task['id'], 'result': 'النص القديم لا يطابق مرة واحدة', 'count': s.count(e['old']), 'file': f})
        open(f, 'w', encoding='utf-8').write(s.replace(e['old'], e['new'], 1)); touched.add(f)
    ok, msg = verify(task, q['guard'])
    if not ok: sh('git checkout -- .'); return logline({'task': task['id'], 'result': 'رُفض', 'why': msg, 'edits': edits})
    br = 'nawa-dev/%s-%s' % (task['id'], datetime.datetime.utcnow().strftime('%m%d%H%M'))
    sh('git config user.name nawa-agent; git config user.email nawa-agent@users.noreply.github.com; git checkout -b ' + br)
    sh('git add ' + ' '.join(touched) + ' && git commit -qm "نواة تنفّذ %s: %s" -m "نفّذه عامل نواة آليًا وتحقق منه؛ ينتظر مراجعة المنسّق"' % (task['id'], task['title']))
    c, o = sh('git push -q origin ' + br)
    logline({'task': task['id'], 'result': 'قُبل ودُفع إلى فرع للمراجعة' if not c else 'قُبل لكن الدفع فشل', 'branch': br, 'why': msg, 'edits': edits, 'push': o[-200:]})
main()
