# أيّ مجزّئ يخصّ أوزان L2؟ يقارن مفردات مجزّئ lm-base ومجزّئ L1 (هل تطابق id→token؟) ثم يقيس بعد مصفوفات التضمين بين L1 وL2 وmuon وlm-base.
import os, json, numpy as np
from huggingface_hub import hf_hub_download as H
T = os.environ.get('HF_TOKEN')
def vocab(repo):
    p = H(repo, 'tokenizer.json', token=T); j = json.load(open(p, encoding='utf8'))
    v = j['model']['vocab']; return v, len(j['model']['merges']), p
va, ma, pa = vocab('kaledgmal/nawa-lm-base'); vb, mb, pb = vocab('kaledgmal/nawa-L1')
print('lm-base مفردات', len(va), 'دمجات', ma, '| L1 مفردات', len(vb), 'دمجات', mb, flush=True)
diff = [t for t in va if vb.get(t) != va[t]]
print('رموز بمعرّف مختلف أو غائبة في L1:', len(diff), diff[:8], flush=True)
print('sha مطابق للملف:', open(pa, 'rb').read() == open(pb, 'rb').read(), flush=True)
def emb(repo):
    z = np.load(H(repo, 'nawa_lm.npz', token=T)); k = [x for x in z.files if z[x].shape[0] == 32000 and z[x].ndim == 2]
    print(repo, 'مفاتيح بحجم المفردات:', k, flush=True); return z[k[0]].astype(np.float32)
E = {r: emb(r) for r in ['kaledgmal/nawa-lm-base', 'kaledgmal/nawa-lm-base-muon', 'kaledgmal/nawa-L1', 'kaledgmal/nawa-L2']}
def rel(a, b): return float(np.linalg.norm(a - b) / (np.linalg.norm(a) + 1e-9))
def rowcos(a, b):
    n = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-9; return float(np.median((a * b).sum(1) / n))
names = list(E)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        print('بعد نسبي %s ↔ %s = %.4f | وسيط جيب التمام %.4f' % (names[i].split('/')[1], names[j].split('/')[1], rel(E[names[i]], E[names[j]]), rowcos(E[names[i]], E[names[j]])), flush=True)
