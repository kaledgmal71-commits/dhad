# يحمّل أوزان المشكِّل المصدَّرة للمتصفح (dia.bin: int8 لكل عمود للمصفوفات وfloat16 للباقي) إلى نموذج numpy
# من tools/dia_model.py، فيعمل على المعالج بدفعات مئات المرات أسرع من جافاسكربت المتصفح.
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import dia_model as M
BASE = os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'assets', 'dia')

def load(base=BASE):
    meta = json.load(open(os.path.join(base, 'dia.json'), encoding='utf-8')); buf = open(os.path.join(base, 'dia.bin'), 'rb').read()
    m = M.Model(meta['cfg']); P = {}
    for t in meta['tensors']:
        n = int(np.prod(t['s']))
        if t['t'] == 'q':
            cols = t['s'][1]; sc = np.frombuffer(buf, np.float32, cols, t['so']); q = np.frombuffer(buf, np.int8, n, t['o']).reshape(t['s'])
            P[t['n']] = (q.astype(np.float32) * sc).astype(np.float32)
        else:
            P[t['n']] = np.frombuffer(buf, np.float16, n, t['o']).astype(np.float32).reshape(t['s'])
    for k in m.p: m.p[k] = M.xp.asarray(P[k])
    letters = meta['letters']; idx = {c: i + 2 for i, c in enumerate(letters)}
    return m, idx, meta['classes']

def predict_conf(m, X, T=None, stride=None):
    """مثل dia_train.predict لكن يعيد أيضًا ثقة الصنف المختار (احتمال softmax) لكل موضع، لتوجيه المشكوك فيه إلى مراجِع ثانٍ."""
    T = T or m.cfg['maxlen']; stride = stride or T // 2; n = len(X); out = np.zeros(n, np.uint8); conf = np.zeros(n, np.float32)
    starts = list(range(0, max(1, n - T + stride), stride)); best = np.full(n, -np.inf)
    for i in range(0, len(starts), 32):
        bs = starts[i:i + 32]
        ids = np.stack([np.pad(X[s:s + T], (0, T - len(X[s:s + T]))) for s in bs]).astype(np.int64)
        z = np.asarray(m.forward(M.xp.asarray(ids))); z = z - z.max(-1, keepdims=True); p = np.exp(z); p /= p.sum(-1, keepdims=True)
        pr = p.argmax(-1); pc = p.max(-1)
        for s, row, rc in zip(bs, pr, pc):
            L = min(T, n - s); idx = np.arange(L); sc = -np.abs(idx - T / 2)
            if s == 0: sc[: T // 2] = 1e9
            sel = sc > best[s:s + L]; out[s:s + L][sel] = row[:L][sel]; conf[s:s + L][sel] = rc[:L][sel]; best[s:s + L][sel] = sc[sel]
    return out, conf
