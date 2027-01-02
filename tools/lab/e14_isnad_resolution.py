# التجربة ١٤: حلّ أسماء الرواة في أسانيد المسند إلى جدول التقريب (٦٬٨٣٧ راويًا)، وفكّ الالتباس بتناسق الطبقات. بلا نموذج عصبي بعد: هذا القياس يحدّد أين يلزم الذكاء الاصطناعي فعلًا.
# (١) التغطية: كم اسمًا يُحلّ بلا التباس/بالتباس/لا يُحلّ. (٢) ذهبي فضّي: الأسماء التي لها سجل واحد مطابق تمامًا تُقصَّر إلى أول ثلاثة رموز (فتلتبس) ويُقاس إرجاعها: أخصّ اسم مقابل تناسق الطبقات على السند.
import collections, json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import isnad_lib as I
from huggingface_hub import hf_hub_download
TK = os.environ.get('HF_TOKEN'); OUT = '/tmp/e14'; os.makedirs(OUT, exist_ok=True); T0 = time.time()
dl = lambda fp: hf_hub_download('kaledgmal/nawa-books-private', fp, repo_type='dataset', token=TK, local_dir=OUT)
def load(fp):
    for ln in open(dl(fp), encoding='utf8'):
        try: yield json.loads(ln)
        except Exception: pass
E_ = (I.parse_index(load('narrators/narrator_index.jsonl')) if os.environ.get('E14_INDEX', '1') != '0' else I.parse_table([r['text'] for fp in ('narrators/narrators_sft.jsonl', 'narrators/narrators_sft_held.jsonl') for r in load(fp) if r['task'] == 'rawi_hukm']))
idx = I.Index(E_); print('سجلات الجدول', len(E_), '| بطبقة', sum(e['tab'] is not None for e in E_), '| بوفاة', sum(e['death'] is not None for e in E_), flush=True)
chains = []
for fp in ('musnad/takhrij_sft.jsonl', 'musnad/takhrij_sft_held.jsonl'):
    for r in load(fp):
        if r['task'] == 'takhrij':
            c = I.chain_names(r['text'].split('\n<|جواب|>')[0])
            if c: chains.append(c)
nn = sum(len(c) for c in chains); print('أسانيد مستخرجة', len(chains), '| أسماء', nn, '| متوسط طول السند', round(nn / max(len(chains), 1), 2), flush=True)
st = collections.Counter(); amb = []; nores = collections.Counter()
for c in chains:
    for q in c:
        cs = idx.candidates(q); ex = idx.candidates(q, exact=True)
        k = 'لا سجل' if not cs else 'سجل واحد' if len(cs) == 1 else 'ملتبس'; st[k] += 1; st['مطابق تمامًا:' + ('نعم' if ex else 'لا')] += 1
        if len(cs) > 1: amb.append(len(cs))
        if not cs: nores[' '.join(q)] += 1
print('تغطية الحل (بالبادئة):', json.dumps({k: round(v / nn, 4) for k, v in st.items()}, ensure_ascii=False), '| وسيط المرشَّحين للملتبس', sorted(amb)[len(amb) // 2] if amb else 0, flush=True)
print('\nعيّنة أسماء بلا سجل — الأكثر تكرارًا (غالبًا ثغرات في الجدول):', flush=True)
for nm, k in nores.most_common(40): print('  %4d  %s' % (k, nm[:90]))
_u = sorted(nores); random.seed(9); print('\nعيّنة عشوائية من الأسماء بلا سجل (ضجيج المحلِّل أو ثغرات):', flush=True)
for nm in random.sample(_u, min(40, len(_u))): print('  -', nm[:110])
print('عدد الأسماء الفريدة بلا سجل', len(nores), '| مجموع ورودها', sum(nores.values()), flush=True)
random.seed(5); acc = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0]); shown = 0
for c in chains:
    gold = []
    for q in c:
        ex = idx.candidates(q, exact=True); gold.append(ex[0][0] if len(ex) == 1 else None)
    deg = [q[:3] if len(q) > 3 else q for q in c]; cands = [idx.candidates(q) for q in deg]
    if not any(g is not None and len(cs) > 1 and g in {i for i, _ in cs} and len(c[p]) > 3 for p, (g, cs) in enumerate(zip(gold, cands))): continue
    r0 = I.resolve(idx, deg, context=False); r1 = I.resolve(idx, deg, context=True); r2 = I.resolve(idx, deg, context=True, rel=True)
    for p, g in enumerate(gold):
        cs = cands[p]
        if g is None or len(cs) < 2 or g not in {i for i, _ in cs} or len(c[p]) <= 3: continue
        b = '٢' if len(cs) == 2 else '٣-٥' if len(cs) <= 5 else '٦+'
        for key in ('الكل', b): a = acc[key]; a[0] += 1; a[1] += r0[p] == g; a[2] += r1[p] == g; a[3] += 1 / len(cs); a[4] += r2[p] == g
    if shown < 3 and len(c) >= 3:
        shown += 1; print('\n## سند:', ' ← '.join(' '.join(q) for q in c[:5]), '\nالمحلول بالسياق:', [(' '.join(idx.E[i]['aliases'][0]) + ' [ط%s]' % idx.E[i]['tab']) if i is not None else None for i in r1[:5]])
print('\nذهبي فضّي (قُصِّر الاسم إلى ٣ رموز فالتبس):', flush=True)
for k in ('الكل', '٢', '٣-٥', '٦+'):
    if k in acc: n, a0, a1, rnd, a2 = acc[k]; print('  ', k, 'ن=%d' % n, '| عشوائي %.3f' % (rnd / n), '| أخصّ اسم %.3f' % (a0 / n), '| تناسق الطبقات %.3f' % (a1 / n), '| طبقات+علاقات %.3f' % (a2 / n), flush=True)
print('زمن', int(time.time() - T0), 'ث', flush=True)
