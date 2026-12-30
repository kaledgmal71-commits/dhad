# تطابق المشغّل numpy ذي الذاكرة مع المرجع الكامل (tools/runtime/reference.py): لوجِتات كل موضع، والتوليد الجشع خطوةً بخطوة.
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'runtime'))
import reference as R
from nawa_np import NawaNP
rng = np.random.default_rng(3); cfg = dict(d=32, L=2, H=4, T=48, V=90); d, hid = 32, 48
W = {'emb.weight': rng.normal(0, .4, (cfg['V'], d)), 'nf.w': 1 + rng.normal(0, .1, d)}
for i in range(cfg['L']):
    p = f'blocks.{i}.'; W[p + 'n1.w'] = 1 + rng.normal(0, .1, d); W[p + 'n2.w'] = 1 + rng.normal(0, .1, d)
    W[p + 'qkv.weight'] = rng.normal(0, .2, (3 * d, d)); W[p + 'o.weight'] = rng.normal(0, .2, (d, d))
    W[p + 'g.weight'] = rng.normal(0, .2, (hid, d)); W[p + 'u.weight'] = rng.normal(0, .2, (hid, d)); W[p + 'dn.weight'] = rng.normal(0, .2, (d, hid))
W = {k: v.astype(np.float32) for k, v in W.items()}; ids = rng.integers(0, cfg['V'], 20).tolist()
full = R.forward(W, cfg, np.asarray(ids)); m = NawaNP(W, cfg)
bad = []
bad.append(('ملء دفعي', float(np.abs(m.feed(ids) - full[-1]).max())))
m.reset(); worst = 0
for t in range(len(ids)): worst = max(worst, float(np.abs(m.feed([ids[t]]) - full[t]).max()))
bad.append(('خطوة بخطوة', worst))
m.reset(); m.feed(ids[:9]); worst = 0
for t in range(9, len(ids)): worst = max(worst, float(np.abs(m.feed([ids[t]]) - full[t]).max()))
bad.append(('مقدّمة ثم خطوات', worst))
g = m.greedy(ids[:6], 10, eos=-1); cur = ids[:6]
for _ in range(10): cur.append(int(R.forward(W, cfg, np.asarray(cur))[-1].argmax()))
bad.append(('توليد جشع', 0.0 if g == cur[6:] else 1.0))
m.reset(); full_h = m._run(ids); m.reset(); inc_h = np.concatenate([m._run([i]) for i in ids]); bad.append(('الحالة الخفية دفعيًّا/تدريجيًّا', float(np.abs(full_h - inc_h).max())))
m.feed(ids[:5]); e1 = m.embed(ids); e2 = NawaNP(W, cfg).embed(ids); bad.append(('embed مستقل عن الحالة السابقة', float(np.abs(e1 - e2).max())))
for n, e in bad: print(n, e); assert e < 1e-3, n
print('تطابق numpy ذي الذاكرة: نجح')
