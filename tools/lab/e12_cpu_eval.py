# التجربة ١٢: تقييم أوزان نواة (L3r افتراضيًّا) على المحجوز بلا GPU ولا حصة كاجل — numpy على معالج GitHub (workflow lab-cpu).
# نفس مقاييس التجربة ١١ (sft_data.judge_gen) ونفس ملفات المحجوز، مع خط أساس بلا نموذج (أكثر إجابة شيوعًا) لتمييز ما يعرفه النموذج عمّا يخمّنه،
# ونماذج من الأجوبة للقراءة، وسرعة التوليد. العيّنات تُؤخذ بالتناوب بين المهام فيبقى التغطية متوازنة إن انتهت الميزانية.
import collections, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lm'))
from nawa_np import NawaNP
import sft_data as S
import numpy as np
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download
T0 = time.time(); TOK = os.environ.get('HF_TOKEN'); REPO = os.environ.get('E12_REPO', 'kaledgmal/nawa-L3r'); OUT = '/tmp/e12'; os.makedirs(OUT, exist_ok=True)
N = int(os.environ.get('E12_N') or 40); MAXNEW = int(os.environ.get('E12_MAXNEW') or 160); BUDGET = float(os.environ.get('E12_BUDGET_MIN') or 95) * 60
if os.environ.get('CHARS') == '1': N, BUDGET = 3, 15 * 60   # تشغيل تجريبي سريع (حقل «أحرف العيّنة» = 1 في lab-cpu): ٣ أمثلة لكل مهمة
dl = lambda repo, fp, typ='model': hf_hub_download(repo, fp, repo_type=typ, token=TOK, local_dir=OUT + '/' + repo.split('/')[1])
cfgj = json.load(open(dl(REPO, 'nawa_lm.json'))); tok = Tokenizer.from_file(dl(REPO, 'tokenizer.json')); z = np.load(dl(REPO, 'nawa_lm.npz'))
cfg = dict(d=cfgj['d'], L=cfgj['L'], H=cfgj['H'], T=cfgj['T']); model = NawaNP({k: z[k] for k in z.files}, cfg); EOS = tok.token_to_id('<eos>')
print('حُمّل', REPO, 'خطوة', cfgj.get('step'), 'val', cfgj.get('val_loss'), 'زمن', int(time.time() - T0), 'ث', flush=True)
rows = []
for fp in os.environ.get('TAKHRIJ_HELD', 'musnad/takhrij_sft_held.jsonl,narrators/narrators_sft_held.jsonl,discourse/discourse_sft_held.jsonl').split(','):
    for ln in open(dl('kaledgmal/nawa-books-private', fp.strip(), 'dataset'), encoding='utf8'):
        try: rows.append(json.loads(ln))
        except Exception: pass
TASKS = ('takhrij', 'ilal', 'rawi_hukm', 'rawi_jarh', 'fatwa', 'tarjih', 'ijaba'); by = collections.defaultdict(list)
for r in rows:
    if r['task'] in TASKS and len(by[r['task']]) < N: by[r['task']].append(r)
order = [r for i in range(N) for t in TASKS for r in by[t][i:i + 1]]
# خط الأساس: أكثر قيمة شيوعًا في المحجوز نفسه (تقدير متساهل للأساس، فالفرق الحقيقي أكبر إن وُجد)
def majority(task, getter):
    vs = [getter(S.split_text(r['text'])[1]) for r in by[task]]; vs = [v for v in vs if v]; c = collections.Counter(vs)
    return (round(c.most_common(1)[0][1] / len(vs), 4), len(vs)) if vs else None
base = {'rawi_hukm.رتبته': majority('rawi_hukm', lambda a: S._field(a, 'رتبته عند ابن حجر')), 'rawi_hukm.طبقته': majority('rawi_hukm', lambda a: S._field(a, 'طبقته في التقريب')),
        'ilal.الحكم': majority('ilal', S._verdict)}
items = []; samples = collections.defaultdict(list); ntok = 0; tgen = 0.0; done = 0
for r in order:
    if time.time() - T0 > BUDGET: print('انتهت الميزانية بعد', done, 'مثالًا', flush=True); break
    pr, an = S.split_text(r['text']); ids = tok.encode(pr).ids
    if len(ids) > cfg['T'] - MAXNEW - 2: continue
    t1 = time.time(); out = model.greedy(ids, MAXNEW, EOS); tgen += time.time() - t1; ntok += len(out) + len(ids)
    pred = tok.decode(out).strip(); items.append((r['task'], S.judge_gen(r['task'], an, pred))); done += 1
    if len(samples[r['task']]) < 2: samples[r['task']].append((pr[-160:], an[:220], pred[:220]))
    if done % 20 == 0: print('..', done, 'مثالًا', int(time.time() - T0), 'ث', round(ntok / max(tgen, 1e-9), 1), 'رمز/ث', flush=True)
res = S.summarize_gen(items)
print('نتيجة التجربة ١٢', json.dumps(res, ensure_ascii=False), flush=True)
print('خط الأساس (أكثر قيمة شيوعًا: نسبة، عدد)', json.dumps(base, ensure_ascii=False), flush=True)
print('السرعة', round(ntok / max(tgen, 1e-9), 1), 'رمز/ث (يشمل المقدّمة)', '| أمثلة', done, '| زمن كلي', int(time.time() - T0), 'ث', flush=True)
for t, ss in samples.items():
    for pr, an, pd in ss: print('\n##', t, '\nالسؤال…', pr.replace('\n', ' '), '\nالمرجع:', an.replace('\n', ' '), '\nالنموذج:', pd.replace('\n', ' '))
