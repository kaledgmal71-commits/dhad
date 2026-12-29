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
EPOCH = '2026-12-28'   # ما قبله استُنفد: فروع مقبولة (فارغة أو بسطر) بلا مراجعة سدّت الطابور خمسة أيام فلا يُحسب؛ العدّ يبدأ من جديد
def _log():
    try:
        for l in open(os.path.join(OUT, 'agent', 'selfdev-log.jsonl'), encoding='utf-8'):
            try: yield json.loads(l)
            except Exception: continue
    except FileNotFoundError: return
def _rej():
    try: return set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rejected.json'), encoding='utf-8')))
    except Exception: return set()
def attempts():
    n = {}
    for r in _log():
        if r.get('task') and (r.get('at') or '') >= EPOCH and (not str(r.get('result', '')).startswith('قُبل') or r.get('branch') in _rej()): n[r['task']] = n.get(r['task'], 0) + 1
    return n
def pending():
    """مهام قُبلت ودُفعت إلى فرع ينتظر مراجعة المنسّق: لا تُكرَّر حتى يُدمج فرعها أو يُرفض."""
    return {r['task'] for r in _log() if r.get('task') and (r.get('at') or '') >= EPOCH and str(r.get('result', '')).startswith('قُبل') and r.get('branch') not in _rej()}
def excerpt(f, rx):
    L = open(f, encoding='utf-8').read().split('\n')
    for i, l in enumerate(L):
        if re.search(rx, l): return '\n'.join(L[max(0, i - 2):i + 3])[:6000]
    return None
def verify(task, guard):
    c, o = sh('node build.js >/dev/null && node site/pages.gen.js >/dev/null'); 
    if c: return False, 'البناء فشل: ' + o[-300:]
    if task.get('test'):   # مهمة إنشاء: معيار القبول اختبار مكتوب مسبقًا؛ يُعاد نصّ إخفاقاته إلى المحاولة التالية
        c, o = sh('node tests/%s.test.js' % task['test'], 600)
        if c: return False, 'اختبار %s فشل:\n%s' % (task['test'], '\n'.join(l for l in o.split('\n') if l.startswith(('✗', 'فشل')))[:1800] or o[-500:])
        for t in TESTS:
            c, o = sh('node tests/%s.test.js' % t, 600)
            if c: return False, 'فشل اختبار %s: %s' % (t, o[-250:])
        return True, 'نجح اختبار %s وكل الاختبارات' % task['test']
    c, o = sh('node tools/parity/run.js', 1500)
    rep = json.load(open(os.environ['PARITY_OUT'])); st = {i['id']: i['status'] for i in rep['items']}
    miss = [i for i in task['items'] if st.get(i) != 'pass']; reg = [i for i in guard if st.get(i) != 'pass']
    if miss: return False, 'بنود المهمة لم تنجح: ' + ','.join(miss)
    if reg: return False, 'تراجع بند ناجح: ' + ','.join(reg)
    for t in TESTS:
        c, o = sh('node tests/%s.test.js' % t, 600)
        if c: return False, 'فشل اختبار %s: %s' % (t, o[-250:])
    return True, 'نجحت بنود المهمة (%d) ولا تراجع في %d بندًا، وكل الاختبارات' % (len(task['items']), len(guard))
def attempt(task, ctx, feedback):
    """محاولة واحدة: يطلب التعديلات من النموذج ويطبّقها. يعيد (نجح؟، رسالة، تعديلات، ملفات)."""
    if task.get('create'):
        f = task['create']
        prompt = ('المهمة: %s\nالمطلوب: %s\n\nاكتب الملف كاملًا (%s) ملفًّا واحدًا مستقلًّا بلا مكتبات خارجية ولا خطوط خارجية. أعده كله داخل كتلة ```html واحدة بلا شرح قبلها أو بعدها.' % (task['title'], task['how'], f))
        feedback = feedback or task.get('hint', '')
        if feedback and os.path.exists(f): prompt += '\n\nهذه صفحتك من المحاولة السابقة (نجحت فيها بنود كثيرة؛ لا تُعد كتابتها من الصفر):\n```html\n%s\n```\nرُفضت لأن الاختبار أخفق في البنود التالية فقط:\n%s\nعدّل الصفحة أعلاه لإصلاح هذه البنود وحدها دون كسر ما نجح، وأعد الملف كاملًا.' % (open(f, encoding='utf-8').read(), feedback)
        elif feedback: prompt += '\n\nالمحاولة السابقة رُفضت لأن الاختبار أخفق في:\n%s' % feedback
        txt, why = agent.ask(prompt, 'أنت مهندس واجهات ويب محترف؛ تكتب صفحات HTML/CSS/JS نظيفة وصحيحة وتلتزم بالمواصفة حرفيًا.', json_out=False, tokens=8000)
        if not txt: return False, 'لا ردّ من النموذج: %s' % why, [], set()
        m = re.search(r'```(?:html)?\s*\n(.*)```', txt, re.S) or re.search(r'```(?:html)?\s*\n(.*)$', txt, re.S)   # حتى آخر سياج: الصفحة نفسها قد تحوي ``` في شيفرتها
        body = (m.group(1) if m else txt).strip()
        if '<html' not in body.lower() and '<!doctype' not in body.lower(): return False, 'الردّ ليس صفحة HTML كاملة', [], set()
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8').write(body + '\n')
        os.makedirs(os.path.join(OUT, 'agent'), exist_ok=True); open(os.path.join(OUT, 'agent', 'last-%s.html' % task['id']), 'w', encoding='utf-8').write(body + '\n')   # للمراجعة بعد الرفض
        return True, '', [{'file': f, 'created': len(body)}], {f}
    prompt = ('المهمة: %s\nالمطلوب: %s\nالأدلة على النقص:\n%s\n\nمقاطع من الكود الحالي (انسخ النص القديم منها حرفيًا):\n%s\n\n'
              'أعد JSON فقط بالشكل {"edits":[{"file":"المسار","old":"نص موجود حرفيًا مرة واحدة في الملف","new":"البديل"}]}. أقل تعديل ممكن، دون لمس غير الملفات: %s.'
              % (task['title'], task['how'], '\n'.join(task['evidence']), '\n\n'.join(ctx), '، '.join(task['files'])))
    if feedback: prompt += '\n\nالمحاولة السابقة رُفضت: %s\nصحّح بناءً على هذا السبب ولا تكرّر الخطأ نفسه.' % feedback
    txt, why = agent.ask(prompt, 'أنت مهندس واجهات ويب يعدّل كودًا موجودًا بدقة؛ لا تخترع دوالّ غير موجودة.', json_out=True, tokens=6000)
    if not txt: return False, 'لا ردّ من النموذج: %s' % why, [], set()
    try: edits = json.loads(txt)['edits']
    except Exception as e: return False, 'ردّ غير صالح: %s' % str(e)[:120], [], set()
    touched = set()
    for e in edits:
        f = e.get('file', '')
        if f not in task['files']: sh('git checkout -- .'); return False, 'ملف خارج نطاق المهمة: %s (المسموح: %s)' % (f, '، '.join(task['files'])), edits, touched
        s = open(f, encoding='utf-8').read()
        if s.count(e['old']) != 1: sh('git checkout -- .'); return False, 'النص القديم يطابق %d مرة في %s (يجب مرة واحدة حرفيًا)' % (s.count(e['old']), f), edits, touched
        open(f, 'w', encoding='utf-8').write(s.replace(e['old'], e['new'], 1)); touched.add(f)
    return True, '', edits, touched
def main():
    q = json.load(open(os.environ.get('QUEUE', 'tools/agent/queue.json'), encoding='utf-8')); open_ids = {t['id'] for t in q['tasks']}; tries = attempts(); wait = pending()
    want = os.environ.get('TASK')
    ready = [t for t in q['tasks'] if (t.get('anchors') or t.get('create')) and t['id'] not in wait and not (set(t['deps']) & open_ids) and tries.get(t['id'], 0) < 6 and not t.get('paused') and (not want or t['id'] == want)]
    if not ready: return logline({'task': None, 'result': 'لا مهمة جاهزة قابلة للتنفيذ الآلي (تبعيات مفتوحة أو بلا مراسٍ أو استُنفدت المحاولات أو فرعها ينتظر المراجعة)'})
    task = ready[0]; ctx = []
    for f, rx in task.get('anchors', []):
        e = excerpt(f, rx)
        if e: ctx.append('### ' + f + '\n' + e)
    feedback = ''; edits = []
    for k in range(1, task.get('rounds', 2) + 1):   # محاولتان: الثانية تُغذَّى بسبب رفض الأولى
        ok, why, edits, touched = attempt(task, ctx, feedback)
        if ok:
            ok, why = verify(task, q['guard'])
            if not ok: sh('git checkout -- .')
        if ok: break
        feedback = why
        print('رُفضت المحاولة %d: %s' % (k, why[:200]), flush=True)
    if not ok: return logline({'task': task['id'], 'result': 'رُفض', 'why': why, 'edits': edits})
    if not touched: return logline({'task': task['id'], 'result': 'رُفض', 'why': 'لا ملف تغيّر: لا شيء يُدفع (كانت فروع فارغة تُسجَّل مقبولة فتسدّ الطابور)', 'edits': edits})
    br = 'nawa-dev/%s-%s' % (task['id'], datetime.datetime.utcnow().strftime('%m%d%H%M'))
    sh('git config user.name nawa-agent; git config user.email nawa-agent@users.noreply.github.com; git checkout -b ' + br)
    sh('git add ' + ' '.join(touched) + ' && git commit -qm "نواة تنفّذ %s: %s" -m "نفّذه عامل نواة آليًا وتحقق منه؛ ينتظر مراجعة المنسّق"' % (task['id'], task['title']))
    c, o = sh('git push -q origin ' + br)
    logline({'task': task['id'], 'result': 'قُبل ودُفع إلى فرع للمراجعة' if not c else 'قُبل لكن الدفع فشل', 'branch': br, 'why': why, 'edits': edits, 'push': o[-200:]})
if __name__ == '__main__': main()
