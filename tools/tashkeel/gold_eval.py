# قياس المشكِّل المحلي على نصوص معاجم الحزمة المشكولة (ذهب مستقل عن تدريبه: فقه/حديث فقط) لكل معجم على حدة،
# ومعايرة الثقة: كم يكون المشكِّل مصيبًا حين تعلو ثقته وحين تنخفض (لتحديد عتبة المراجِع الثاني).
# عتبات مسجَّلة قبل التشغيل: نجاح المشكِّل في معجم إن كان DER بلا حركة آخر الكلمة ≤ ١٠٪ (عتبة ميثاق المشكِّل)؛ يُبلَّغ بالأرقام كما هي.
import os, sys, json, re, random, subprocess, shutil
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, dia_np, diacritizer_data as DD
from huggingface_hub import hf_hub_download
N_PER = int(os.environ.get('N_PER', '300')); DENS = 0.6
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
def run(c): return subprocess.run(c, capture_output=True).returncode == 0
ok = (shutil.which('7z') and run(['7z', 'x', '-y', '-o' + out, p])) or (shutil.which('bsdtar') and run(['bsdtar', '-xf', p, '-C', out]))
if not ok:
    subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True); ok = run(['unar', '-q', '-f', '-o', out, p])
f = [os.path.join(d, x) for d, _, fs in os.walk(out) for x in fs if x == 'lexicon_roots.jsonl'][0]
DIA = re.compile('[\u064b-\u0652]'); AR = re.compile('[\u0621-\u064a]')
rnd = random.Random(1); pool = {}
for ln in open(f, encoding='utf-8'):
    o = json.loads(ln)
    for src, txt in o['texts'].items():
        for l in txt.split('\n'):
            n = len(AR.findall(l))
            if n >= 40 and len(DIA.findall(l)) / n >= DENS: pool.setdefault(src, []).append(l[:400])
m, idx, classes = dia_np.load()
print('أسطر مؤهلة لكل معجم:', {k: len(v) for k, v in sorted(pool.items(), key=lambda kv: -len(kv[1]))}, flush=True)
allc, allok = [], []
for src, ls in sorted(pool.items(), key=lambda kv: -len(kv[1])):
    if len(ls) < 50: continue
    rnd.shuffle(ls); X, Y = [], []
    for l in ls[:N_PER]:
        x, y = DD.encode2(l)
        if len(x) < 3: continue
        X += [x, np.array([1], np.uint8)]; Y += [y, np.array([0], np.uint8)]
    X, Y = np.concatenate(X), np.concatenate(Y); pr, cf = dia_np.predict_conf(m, X)
    L = X > 1; nxt = np.append(X[1:], 1); last = L & (nxt == 1); bad = (pr != Y) & L
    print(f'{src}: أحرف {int(L.sum())} DER كل {bad[L].mean():.4f} | بلا حركة آخر الكلمة {bad[L & ~last].mean():.4f}', flush=True)
    sel = L & ~last; allc.append(cf[sel]); allok.append(~bad[sel])
c = np.concatenate(allc); k = np.concatenate(allok)
print('معايرة الثقة (بلا حركة آخر الكلمة): إصابة المشكِّل حسب شريحة الثقة')
for lo, hi in [(0, .5), (.5, .7), (.7, .85), (.85, .95), (.95, .99), (.99, 1.01)]:
    s = (c >= lo) & (c < hi); print(f'  [{lo},{hi}) حصّة {s.mean():.3f} إصابة {k[s].mean() if s.any() else float("nan"):.3f}', flush=True)
