# يتحقق أن مشغّل numpy للمشكِّل يطابق مرجع التصدير (أول ١٩٠ موضعًا، كما في tests/dia.test.js) وأن الجملة المعروفة تُشكَّل بلا تغيير حروفها.
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, dia_np, dia_train as T
m, idx, classes = dia_np.load(); assert m.nparams == 10668687, m.nparams
r = json.load(open(os.path.join(dia_np.BASE, 'ref.json'))); X = np.array(r['x']); Y = np.array(r['y'])
pr = T.predict(m, X); n = 190; L = X[:n] > 1; ag = float((pr[:n][L] == Y[:n][L]).mean()); print('agreement', round(ag, 4), 'letters', int(L.sum()))
assert ag >= 0.99, 'تطابق المرجع'
def diacritize(text):
    clean = ''.join(c for c in text if not ('ً' <= c <= 'ْ' or c in 'ٰـ')); xs, mp, sep = [], [], True
    for i, c in enumerate(clean):
        if c in idx: xs.append(idx[c]); mp.append(i); sep = False
        elif not sep: xs.append(1); mp.append(-1); sep = True
    y = T.predict(m, np.array(xs)); cl = {mp[i]: classes[y[i]] for i in range(len(xs)) if mp[i] >= 0 and y[i] > 0}
    return ''.join(c + cl.get(i, '') for i, c in enumerate(clean)), clean
out, clean = diacritize('إنما الأعمال بالنيات')
print(out); assert ''.join(c for c in out if not ('ً' <= c <= 'ْ' or c in 'ٰـ')) == clean and len(out) > len(clean)
print('نجح')
