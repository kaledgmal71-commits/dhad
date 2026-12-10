# عامل نواة: مهام دورية تعمل في GitHub Actions بلا تدخّل، يستدعي نموذج التوليد عبر /api/agent (توثيق OIDC بلا أسرار منسوخة)،
# ويكتب مخرجاته في فرع builder-results تحت agent/ للمراجعة؛ لا يلمس main ولا يطبّق شيئًا بنفسه.
import json, os, sys, time, datetime, urllib.request, urllib.error
BASE = os.environ.get('NAWA_AGENT_URL', 'https://dhad-lang-beta.vercel.app')
MAX_CALLS = int(os.environ.get('MAX_CALLS', '7'))
calls = 0
def oidc():
    u = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] + '&audience=nawa-agent'
    r = urllib.request.Request(u, headers={'Authorization': 'Bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    return json.load(urllib.request.urlopen(r, timeout=30))['value']
def ask(prompt, system='', json_out=False, search=False, tokens=4000):
    """نداء واحد؛ يرجع (النص | None، سبب). يتوقف عند نفاد الحصة بلا إعادة محاولة مكلفة."""
    global calls
    if calls >= MAX_CALLS: return None, 'cap'
    calls += 1
    body = json.dumps({'prompt': prompt, 'system': system, 'json': json_out, 'search': search, 'maxTokens': tokens}).encode()
    last = 'net'
    for attempt in range(2):
        try:
            r = urllib.request.Request(BASE + '/api/agent', data=body, headers={'Authorization': 'Bearer ' + oidc(), 'content-type': 'application/json'})
            return json.load(urllib.request.urlopen(r, timeout=120))['text'], 'ok'
        except urllib.error.HTTPError as e:
            if e.code in (503, 429): return None, 'quota'
            try: last = 'http%d:%s' % (e.code, e.read()[:120].decode('utf-8', 'replace'))
            except Exception: pass
            if e.code in (401, 400): return None, 'http%d' % e.code
            if not last.startswith('http'): last = 'http%d' % e.code
        except Exception as e: last = type(e).__name__
        time.sleep(5)
    return None, last
def log(out, rec):
    os.makedirs(os.path.join(out, 'agent'), exist_ok=True)
    rec['at'] = datetime.datetime.utcnow().isoformat() + 'Z'
    with open(os.path.join(out, 'agent', 'log.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
SYS = 'أنت عامل في مشروع نواة (ضاد): مساعد عربي متخصص في العلوم الشرعية واللغة العربية يُبنى بلغة ضاد. اكتب بالعربية الفصيحة، موجزًا، وبلا اختلاق: كل معلومة خارجية لها مصدر برابط، وما لا تعرفه تقوله.'
def fetch_json(u):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'nawa-agent'}), timeout=30))
    except Exception: return None
def task_digest(out, day):
    """مستجدات حقيقية من واجهات Hugging Face العامة (أوراق اليوم + نماذج عربية رائجة)، ثم يختار النموذج منها ما ينفعنا؛ كل رابط من البيانات لا من توليد النموذج."""
    cand = []
    for x in (fetch_json('https://huggingface.co/api/daily_papers?limit=30') or []):
        pp = x.get('paper', {}); cand.append({'kind': 'paper', 'title': pp.get('title', ''), 'abstract': (pp.get('summary') or '')[:400], 'url': 'https://huggingface.co/papers/' + str(pp.get('id', ''))})
    for q in ('arabic', 'qwen', 'llama'):
        for m in (fetch_json('https://huggingface.co/api/models?search=%s&sort=trendingScore&limit=8' % q) or []):
            cand.append({'kind': 'model', 'title': m.get('id', ''), 'abstract': 'تنزيلات %s، إعجابات %s' % (m.get('downloads'), m.get('likes')), 'url': 'https://huggingface.co/' + m.get('id', '')})
    if not cand: return {'task': 'digest', 'ok': False, 'why': 'nodata'}
    p = ('مشروع نواة يبني نموذجًا عربيًّا متخصصًا في الشريعة والحديث ويدرّبه بموارد مجانية. هذه مستجدات حقيقية (عناوين وروابط):\n%s\n\n'
         'اختر منها ما ينفع المشروع فعلًا (نماذج مفتوحة تدعم العربية، تدريب وضبط أرخص، وكلاء ومهارات، تقييم الإسناد والهلوسة). '
         'أعد JSON فقط: {"items":[{"title":"","why_for_us":"","action":"","url":"من القائمة حرفيًّا"}]} بحد أقصى ٥ عناصر، ولا تذكر رابطًا ليس في القائمة.') % '\n'.join('- [%s] %s | %s | %s' % (c['kind'], c['title'], c['abstract'][:110], c['url']) for c in cand[:28])
    t, why = ask(p, SYS, json_out=True, tokens=2500)
    if not t: return {'task': 'digest', 'ok': False, 'why': why}
    try:
        a = min(i for i in (t.find('['), t.find('{')) if i >= 0); j = json.loads(t[a:t.rindex(']' if t[a] == '[' else '}') + 1])
        items = j if isinstance(j, list) else j['items']
    except Exception: return {'task': 'digest', 'ok': False, 'why': 'json', 'raw': t[:300]}
    allowed = {c['url'] for c in cand}
    items = [i for i in items if i.get('url') in allowed]
    with open(os.path.join(out, 'agent', 'digest-%s.json' % day), 'w', encoding='utf-8') as f: json.dump(items, f, ensure_ascii=False, indent=1)
    return {'task': 'digest', 'ok': True, 'n': len(items)}
def task_corpus(out, day):
    d = json.load(open('tests/data/completeness.json', encoding='utf-8'))
    cls = sorted(d)[int(time.time() // 10800) % len(d)]
    have = d[cls]
    p = ('هذه أسئلة موجودة في فئة «%s» من مجموعة اختبار لمحادثة عربية متخصصة:\n%s\n\nاكتب ٢٠ سؤالًا جديدًا في الفئة نفسها بصياغات متنوعة جدًّا (فصحى وعامّية خفيفة، قصيرة وطويلة، أخطاء إملائية شائعة، أسلوب سائل حقيقي)، '
         'لا تكرر ما سبق ولا تخترع نصوصًا منسوبة. أعد JSON فقط: {"questions":["..."]}') % (cls, '\n'.join('- ' + q for q in have[:30]))
    t, why = ask(p, SYS, json_out=True, tokens=3000)
    if not t: return {'task': 'corpus', 'ok': False, 'why': why, 'class': cls}
    try: qs = [q for q in json.loads(t)['questions'] if isinstance(q, str) and 6 < len(q) < 300 and q not in have]
    except Exception: return {'task': 'corpus', 'ok': False, 'why': 'json', 'class': cls}
    with open(os.path.join(out, 'agent', 'corpus-%s-%s.json' % (day, cls)), 'w', encoding='utf-8') as f: json.dump({'class': cls, 'questions': qs}, f, ensure_ascii=False, indent=1)
    return {'task': 'corpus', 'ok': True, 'class': cls, 'n': len(qs)}
def head_ok(u):
    """الرابط يُقبل إن أجاب فعلًا (لا نثق بروابط النموذج)."""
    for m in ('HEAD', 'GET'):
        try:
            r = urllib.request.Request(u, method=m, headers={'User-Agent': 'nawa-agent'})
            return urllib.request.urlopen(r, timeout=20).status < 400
        except Exception: pass
    return False
def open_gaps():
    """بنود الجرد غير المنجزة (⬜ أو ◐) من docs/جرد-النواقص-الكامل.md؛ المصدر الواحد للنواقص."""
    out = []
    try:
        for ln in open('docs/جرد-النواقص-الكامل.md', encoding='utf-8'):
            if ln.startswith('|') and ('⬜' in ln or '◐' in ln):
                c = [x.strip() for x in ln.strip().strip('|').split('|')]
                if len(c) >= 2: out.append((c[0], c[1]))
    except Exception: pass
    return out
def task_research(out, day):
    """بحث موثَّق لبند من الجرد: ما الجديد المفيد (نماذج مفتوحة، أوراق، طرق، بيانات) بروابط يتحقق العامل من حياتها قبل الحفظ."""
    gaps = open_gaps()
    if not gaps: return {'task': 'research', 'ok': False, 'why': 'nogaps'}
    item, status = gaps[int(time.time() // 10800) % len(gaps)]
    p = ('بند ناقص في مشروع نواة: «%s» — حالته: %s.\n'
         'ابحث في الويب عن أحدث ما يفيد في سدّه بموارد مجانية: مكتبات أو نماذج مفتوحة أو أوراق أو بيانات عربية أو طرق تنفيذ. '
         'ويكيبيديا للاستئناس فقط وليست مرجعًا. اذكر لكل نتيجة رابطها الأصلي وما يفعله لنا خطوة بخطوة وما قد يعيقه. '
         'ولا تذكر شيئًا لم تجده في بحثك. أعد نصًّا موجزًا بنقاط.') % (item, status)
    t, why = ask(p, SYS, search=True, tokens=3500)
    if not t: return {'task': 'research', 'ok': False, 'why': why, 'item': item}
    import re
    urls = list(dict.fromkeys(re.findall(r'https?://[^\s)\]>\'"،]+', t)))[:12]
    live = [u for u in urls if head_ok(u)]
    dead = [u for u in urls if u not in live]
    os.makedirs(os.path.join(out, 'agent'), exist_ok=True)
    with open(os.path.join(out, 'agent', 'research-%s-%d.md' % (day, int(time.time() // 10800) % 1000)), 'w', encoding='utf-8') as f:
        f.write('# %s\n\nالحالة: %s\n\n%s\n\n## روابط تحقّق العامل من حياتها\n%s\n\n## روابط لم تُفتح (لا يُعتمد عليها)\n%s\n' % (item, status, t, '\n'.join('- ' + u for u in live) or '- لا شيء', '\n'.join('- ' + u for u in dead) or '- لا شيء'))
    return {'task': 'research', 'ok': True, 'item': item, 'live': len(live), 'dead': len(dead)}
def task_inbox(out, day):
    """صندوق وارد المشرف: أحدث مخرجات العامل في ملف واحد يقرؤه المشرف أول كل جلسة ويقرّر ما يُضمّ إلى المشروع."""
    d = os.path.join(out, 'agent'); os.makedirs(d, exist_ok=True)
    fs = sorted(os.listdir(d), reverse=True)
    lines = ['# صندوق وارد المشرف — %s' % day, '']
    for pre, title in (('research-', 'بحث موثَّق لبنود الجرد'), ('digest-', 'مستجدات'), ('corpus-', 'أسئلة اختبار مقترحة')):
        sel = [f for f in fs if f.startswith(pre)][:4]
        lines.append('## ' + title)
        lines += ['- agent/' + f for f in sel] or ['- لا شيء بعد']
        lines.append('')
    with open(os.path.join(d, 'INBOX.md'), 'w', encoding='utf-8') as f: f.write('\n'.join(lines))
    return {'task': 'inbox', 'ok': True}
TASKS = [task_digest, task_research, task_corpus, task_inbox]
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out'
    day = datetime.datetime.utcnow().strftime('%Y%m%d')
    for t in TASKS:
        r = t(out, day); log(out, r); print(json.dumps(r, ensure_ascii=False))
        if r.get('why') in ('quota', 'cap', 'http401'): break
