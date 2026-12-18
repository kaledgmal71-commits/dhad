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
