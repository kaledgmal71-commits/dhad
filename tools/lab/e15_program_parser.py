# التجربة ١٥: هل يكفي نموذجٌ صغير جدًّا (~١٫٤ مليون) لـ«فهم» السؤال وتحويله إلى استدعاء أداة على جداولنا، بدل حفظ الوقائع في الأوزان؟
# الأدوات: حال_الراوي، أقوال_النقاد، تخريج، معجم. التقسيم: كيانات محجوزة (أسماء رواة/متون/جذور لم تُرَ) × قوالب صياغة مرئية وغير مرئية. الأساس: محلِّل نمطي من قوالب التدريب.
# المقياس: تطابق البرنامج تمامًا (الأداة والوسيط المنسوخ حرفيًّا). التشغيل: lab-cpu (يثبّت torch للمعالج عند اسم السكربت e15). CHARS=1 تجريبي سريع.
import re, collections, json, math, os, random, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import parser_data as P
import torch, torch.nn as nn, torch.nn.functional as F
from huggingface_hub import hf_hub_download
T0 = time.time(); TK = os.environ.get('HF_TOKEN'); SMOKE = os.environ.get('CHARS') == '1'; OUT = '/tmp/e15'; os.makedirs(OUT, exist_ok=True)
MIN = 2.0 if SMOKE else float(os.environ.get('E15_MIN') or 85); NENT = 60 if SMOKE else 3000; NEV = 10 if SMOKE else 60; MAXLEN = 400; SEED = int(os.environ.get('E15_SEED') or 0); EXTRA = os.environ.get('E15_EXTRA', '1') != '0'; GEN = os.environ.get('E15_GEN', '1') != '0'; torch.manual_seed(SEED); random.seed(SEED); torch.set_num_threads(os.cpu_count() or 2)
dl = lambda fp: hf_hub_download('kaledgmal/nawa-books-private', fp, repo_type='dataset', token=TK, local_dir=OUT)
def rows(fp):
    try:
        for ln in open(dl(fp), encoding='utf8'):
            try: yield json.loads(ln)
            except Exception: pass
    except Exception as e: print('تعذّر', fp, repr(e)[:80], flush=True)
ents = collections.defaultdict(set)
for fp in ('narrators/narrators_sft.jsonl', 'narrators/narrators_sft_held.jsonl'):
    for r in rows(fp):
        m = re.search(r'ما (?:حال الراوي|أقوال النقاد في الراوي) (.+?)؟\n', r['text'])
        if m and len(m.group(1)) <= 70: ents['حال_الراوي'].add((m.group(1),)); ents['أقوال_النقاد'].add((m.group(1),))
for fp in ('musnad/takhrij_sft.jsonl', 'musnad/takhrij_sft_held.jsonl'):
    for r in rows(fp):
        m = re.search(r'خرّج الحديث:.*?«([^»]+)»', r['text'].split('\n<|جواب|>')[0], re.S)
        if m:
            w = m.group(1).split()
            if len(w) >= 5: ents['تخريج'].add((' '.join(w[:14]),))
for fp in ('lexicon/lexicon_sft.jsonl', 'lexicon/lexicon_sft_held.jsonl'):
    for r in rows(fp):
        m = re.search(r'ما ورد في «(.+?)» في مادة \((.+?)\)؟', r['text'])
        if m and len(m.group(2)) <= 12: ents['معجم'].add((m.group(1), m.group(2)))
E = {k: sorted(v)[:] for k, v in ents.items()}; rnd = random.Random(1)
for k in E: rnd.shuffle(E[k]); E[k] = E[k][:NENT]
print('بذرة', SEED, 'صياغات إضافية', EXTRA, 'مولَّدة', GEN, flush=True)
print('كيانات', {k: len(v) for k, v in E.items()}, flush=True)
tr, ts, tu, tg = P.make(E, per_entity=6 if GEN else (4 if EXTRA else 3), extra=EXTRA, gen=GEN, with_gen_test=True)
print('تدريب', len(tr), 'اختبار', len(ts), len(tu), len(tg), flush=True)
def cap(xs, n):
    by = collections.defaultdict(list)
    for x in xs: by[x[2]].append(x)
    return [x for k in sorted(by) for x in by[k][:n]]
ts, tu, tg = cap(ts, NEV), cap(tu, NEV), cap(tg, NEV); tr = [x for x in tr if len(x[0]) + len(x[1]) + 3 < MAXLEN]
print('أمثلة تدريب', len(tr), '| اختبار مرئي', len(ts), '| اختبار غير مرئي', len(tu), flush=True)
chars = sorted({c for x in tr + ts + tu for s in x[:2] for c in s}); PAD, BOS, SEP, EOS, UNK = 0, 1, 2, 3, 4; cid = {c: i + 5 for i, c in enumerate(chars)}; V = len(cid) + 5; itc = {i: c for c, i in cid.items()}
enc = lambda s: [cid.get(c, UNK) for c in s]; dec = lambda ids: ''.join(itc.get(i, '') for i in ids)
class Net(nn.Module):
    def __init__(s, V, d=160, L=4, H=4, T=MAXLEN):
        super().__init__(); s.emb = nn.Embedding(V, d); s.pos = nn.Embedding(T, d)
        s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, H, 4 * d, 0.0, batch_first=True, norm_first=True, activation='gelu'), L, enable_nested_tensor=False); s.ln = nn.LayerNorm(d)
    def forward(s, x):
        n = x.shape[1]; h = s.emb(x) + s.pos(torch.arange(n)); mask = torch.triu(torch.ones(n, n, dtype=torch.bool), 1)
        return F.linear(s.ln(s.enc(h, mask=mask)), s.emb.weight)
net = Net(V); print('معاملات', sum(p.numel() for p in net.parameters()), '| مفردات', V, flush=True)
def batch(items):
    seqs, labs = [], []
    for q, p, _ in items:
        a = [BOS] + enc(q) + [SEP]; b = enc(p) + [EOS]; seqs.append(a + b); labs.append([-100] * len(a) + b)
    n = max(map(len, seqs)); x = torch.full((len(seqs), n), PAD); y = torch.full((len(seqs), n), -100)
    for i, (s, l) in enumerate(zip(seqs, labs)): x[i, :len(s)] = torch.tensor(s); y[i, :len(l)] = torch.tensor(l)
    return x, y
opt = torch.optim.AdamW(net.parameters(), lr=2e-3, betas=(0.9, 0.95), weight_decay=0.01); BS = 32; step = 0; t1 = time.time(); ema = None; net.train()
while time.time() - t1 < MIN * 60:
    fr = (time.time() - t1) / (MIN * 60); lr = 2e-3 * min(1, (step + 1) / 100) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * fr)))
    for g in opt.param_groups: g['lr'] = lr
    x, y = batch(random.sample(tr, BS)); lg = net(x[:, :-1]); loss = F.cross_entropy(lg.reshape(-1, V), y[:, 1:].reshape(-1), ignore_index=-100)
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); step += 1; ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
    if step % 100 == 0: print('خطوة', step, 'خسارة %.4f' % ema, 'lr %.2e' % lr, int(time.time() - t1), 'ث', flush=True)
print('انتهى التدريب: خطوات', step, 'خسارة', round(ema, 4), flush=True)
@torch.no_grad()
def parse(q):
    net.eval(); ids = [BOS] + enc(q) + [SEP]; out = []
    for _ in range(MAXLEN - len(ids) - 1):
        nx = int(net(torch.tensor([ids + out]))[0, -1].argmax())
        if nx == EOS: break
        out.append(nx)
    return dec(out)
import difflib
TAB = {t: [set(a[k] for a in ents[t]) for k in range(2 if t == 'معجم' else 1)] for t in ents if t != 'تخريج'}
def link(q, pr, tool):
    """ربط الكيان بالجدول (كما سيفعل المنفِّذ): الوسيط الذي ليس في الجدول يُستبدل بأطول مدخل جدولي وارد حرفيًّا في السؤال، وإلا بأقرب مدخل."""
    m = re.match(r'^([^(]+)\((.*)\)$', pr, re.S)
    if not m or tool not in TAB: return pr
    args = re.findall(r'"([^"]*)"', m.group(2)); out = []
    for k, a in enumerate(args):
        tab = TAB[tool][min(k, len(TAB[tool]) - 1)]
        if a in tab: out.append(a); continue
        c = [e for e in tab if e in q]
        if c: out.append(max(c, key=len)); continue
        cm = difflib.get_close_matches(a, list(tab), n=1, cutoff=0.8); out.append(cm[0] if cm else a)
    return '%s(%s)' % (m.group(1), ', '.join('"%s"' % x.replace('"', "'") for x in out))
FILL = {'إيه', 'ايه', 'لو', 'سمحت', 'من', 'فضلك', 'يا', 'نواة', 'رجاء', 'بسرعة', 'ده', 'دا', 'هذا', 'هذه', 'ياريت', 'لوسمحت', 'ممكن', 'الحديث', 'الراوي'}
def glink(q, pr, tool):
    """ربط محروس: لا يُستبدل الوسيط بمدخل الجدول إلا إن كان الفرق كلمات حشو فقط (أو حرفًا مبدَّلًا بكلمات متساوية)؛ وإلا يبقى كما هو فيمتنع المنفِّذ. يمنع تحويل اسم مختلَق إلى اسم حقيقي أقصر منه."""
    m = re.match(r'^([^(]+)\((.*)\)$', pr, re.S)
    if not m or tool not in TAB: return pr
    args = re.findall(r'"([^"]*)"', m.group(2)); out = []
    for k, a in enumerate(args):
        tab = TAB[tool][min(k, len(TAB[tool]) - 1)]
        if a in tab: out.append(a); continue
        c = [e for e in tab if e in q]; best = max(c, key=len) if c else None
        if best is None:
            cm = difflib.get_close_matches(a, list(tab), n=1, cutoff=0.9); best = cm[0] if cm and len(cm[0].split()) == len(a.split()) else None
        if best is not None:
            aw, ew = a.split(), best.split()
            if set(ew) <= set(aw) and set(aw) - set(ew) <= FILL: out.append(best); continue
            if len(aw) == len(ew) and difflib.SequenceMatcher(None, a, best, autojunk=False).ratio() >= 0.9: out.append(best); continue
        out.append(a)
    return '%s(%s)' % (m.group(1), ', '.join('"%s"' % x.replace('"', "'") for x in out))
rx = P.regex_parser(extra=EXTRA, gen=GEN); res = {}
for name, S in (('قوالب مرئية', ts), ('قوالب غير مرئية', tu), ('أسلوب مولَّد محجوز', tg)):
    R = collections.defaultdict(lambda: collections.Counter()); shown = 0
    for q, gold, tool in S:
        pr = parse(q); b = rx(q)
        for key in (tool, 'الكل'):
            c = R[key]; c['n'] += 1; c['نموذج'] += pr == gold; c['نمطي'] += b == gold; c['أداة صحيحة'] += pr.split('(')[0] == gold.split('(')[0]; c['نموذج+ربط الجدول'] += link(q, pr, tool) == gold
        if pr != gold and shown < 4: shown += 1; print('\n## خطأ [%s]' % name, '\nالسؤال:', q[:140], '\nالمرجع:', gold[:140], '\nالنموذج:', pr[:140])
    res[name] = {k: {m: (round(v / c['n'], 4) if m != 'n' else v) for m, v in c.items()} for k, c in R.items()}
print('\nنتيجة التجربة ١٥', json.dumps(res, ensure_ascii=False), flush=True)

# ---- خط كامل: سؤال ← محلّل ← (ربط بالجدول؟) ← منفِّذ على جداول المعرفة الحقيقية (كلها، بما فيها المحجوز) ----
if os.environ.get('E15_PIPE', '1') != '0':
    try:
        import tool_exec as X
        kb = X.KB()
        for fps in (('narrators/narrators_sft.jsonl', 'narrators/narrators_sft_held.jsonl'), ('musnad/takhrij_sft.jsonl', 'musnad/takhrij_sft_held.jsonl'), ('lexicon/lexicon_sft.jsonl', 'lexicon/lexicon_sft_held.jsonl')):
            for fp in fps: kb.load(fp, rows(fp))
        print('جداول المعرفة', {t: sum(len(v) for v in kb.t[t].values()) for t in kb.t}, flush=True)
        def run(q, tool, policy):
            pr = parse(q); return X.execute(link(q, pr, tool) if policy == 'مع ربط' else glink(q, pr, tool) if policy == 'ربط محروس' else pr, kb)
        pres = {}
        for name, S in (('قوالب مرئية', ts), ('قوالب غير مرئية', tu), ('أسلوب مولَّد محجوز', tg)):
            for pol in ('مع ربط', 'بلا ربط', 'ربط محروس'):
                c = collections.Counter(); shown = 0
                for q, gold, tool in S:
                    r = run(q, tool, pol); g = X.execute(gold, kb); c['n'] += 1
                    if r['records'] and r['records'] == g['records'] and r['status'] == 'found': c['صحيح'] += 1
                    elif r['status'] in ('not_found', 'error'): c['امتناع'] += 1
                    else: c['خطأ'] += 1
                    if pol == 'ربط محروس' and not (r['records'] and r['records'] == g['records']) and shown < 6: shown += 1; print('   إخفاق [%s|%s] س: %s | برنامج: %s | مرجع: %s | حالة: %s' % (name, tool, q[:90], parse(q)[:110], gold[:80], r['status']), flush=True)
                pres[name + ' | ' + pol] = {k: (round(v / c['n'], 4) if k != 'n' else v) for k, v in c.items()}
        # خارج المجال: كيانات مختلقة غير موجودة في الجدول؛ الصحيح أن يمتنع النظام
        rr = random.Random(7); names = [k for k in kb.t['حال_الراوي'] if len(k.split()) >= 3]; lex = [k for k in kb.t['معجم']]; mat = [k for k in kb.t['تخريج']]
        fab = []
        for _ in range(NEV):
            a, b = rr.sample(names, 2); nm = ' '.join(a.split()[:2] + b.split()[2:])
            if nm not in kb.t['حال_الراوي']:
                for tool in ('حال_الراوي', 'أقوال_النقاد'): fab.append((P.render(tool, rr.choice(P.T[tool][P.SEEN]), (nm,), rr), tool))
            (l1, r1), (l2, r2) = rr.sample(lex, 2); lx = 'معجم ' + l1.split()[-1] + ' الوهمي'
            fab.append((P.render('معجم', rr.choice(P.T['معجم'][P.SEEN]), (lx, r1), rr), 'معجم'))
            w = rr.choice(mat).split(); rr.shuffle(w); mm = ' '.join(w)
            if mm not in kb.t['تخريج']: fab.append((P.render('تخريج', rr.choice(P.T['تخريج'][P.SEEN]), (mm,), rr), 'تخريج'))
        for pol in ('مع ربط', 'بلا ربط', 'ربط محروس'):
            c = collections.Counter()
            for q, tool in fab:
                r = run(q, tool, pol); c['n'] += 1; c['قبول خاطئ'] += r['status'] in ('found', 'ambiguous')
            pres['خارج المجال | ' + pol] = {'n': c['n'], 'قبول خاطئ': round(c['قبول خاطئ'] / c['n'], 4)}
        print('\nنتيجة الخط الكامل', json.dumps(pres, ensure_ascii=False), flush=True)
    except Exception:
        import traceback; traceback.print_exc(); print('تعذّر الخط الكامل؛ نتائج المحلّل أعلاه سليمة', flush=True)
print('زمن كلي', int(time.time() - T0), 'ث', flush=True)
