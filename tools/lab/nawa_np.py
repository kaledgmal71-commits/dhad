# تشغيل نواة على المعالج بـnumpy فقط (بلا torch ولا GPU): ملء دفعي للمقدّمة ثم خطوة واحدة لكل رمز بذاكرة مفاتيح/قيم.
# البنية مطابقة لـtrain.py وtools/runtime/reference.py: RMSNorm + RoPE + SwiGLU + انتباه سببي + أوزان إدخال/إخراج مشتركة.
import numpy as np

def _rms(x, w): return x / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-6) * w

class NawaNP:
    def __init__(s, W, cfg):
        s.W = {k: np.asarray(v, dtype=np.float32) for k, v in W.items()}; s.d, s.L, s.H, s.T = cfg['d'], cfg['L'], cfg['H'], cfg['T']; s.hd = s.d // s.H
        inv = 1.0 / (10000 ** (np.arange(0, s.hd, 2, dtype=np.float32) / s.hd)); f = np.outer(np.arange(s.T, dtype=np.float32), inv)
        s.cos, s.sin = np.cos(f).astype(np.float32), np.sin(f).astype(np.float32); s.reset()

    def reset(s):
        s.pos = 0; s.K = [np.zeros((s.H, s.T, s.hd), np.float32) for _ in range(s.L)]; s.V = [np.zeros((s.H, s.T, s.hd), np.float32) for _ in range(s.L)]

    def _rope(s, x, p0):
        n = x.shape[1]; c, sn = s.cos[p0:p0 + n][None], s.sin[p0:p0 + n][None]; x1, x2 = x[..., 0::2], x[..., 1::2]
        o = np.empty_like(x); o[..., 0::2] = x1 * c - x2 * sn; o[..., 1::2] = x1 * sn + x2 * c; return o

    def _run(s, ids):
        """يمرّر ids عبر الطبقات ويعيد الحالة الخفية (n,d) قبل التطبيع النهائي، ويحدّث الذاكرة والموضع."""
        W, d, H, hd = s.W, s.d, s.H, s.hd; n = len(ids); p0 = s.pos
        if p0 + n > s.T: raise ValueError('تجاوز طول السياق')
        h = W['emb.weight'][np.asarray(ids)]
        for i in range(s.L):
            p = f'blocks.{i}.'; a = _rms(h, W[p + 'n1.w']) @ W[p + 'qkv.weight'].T
            q, k, v = [a[:, j * d:(j + 1) * d].reshape(n, H, hd).transpose(1, 0, 2) for j in range(3)]
            q, k = s._rope(q, p0), s._rope(k, p0); s.K[i][:, p0:p0 + n], s.V[i][:, p0:p0 + n] = k, v
            sc = q @ s.K[i][:, :p0 + n].transpose(0, 2, 1) / np.sqrt(hd)
            if n > 1: sc[:, :, p0:] += np.triu(np.full((n, n), -1e30, np.float32), 1)
            sc = np.exp(sc - sc.max(-1, keepdims=True)); sc /= sc.sum(-1, keepdims=True)
            o = (sc @ s.V[i][:, :p0 + n]).transpose(1, 0, 2).reshape(n, d); h = h + o @ W[p + 'o.weight'].T
            m = _rms(h, W[p + 'n2.w']); g = m @ W[p + 'g.weight'].T; u = m @ W[p + 'u.weight'].T; h = h + ((g / (1 + np.exp(-g))) * u) @ W[p + 'dn.weight'].T
        s.pos += n; return h

    def feed(s, ids):
        """يغذّي ids (مقدّمة أو رمزًا واحدًا) ويعيد لوجِتات الرمز التالي (V,)."""
        return _rms(s._run(ids)[-1], s.W['nf.w']) @ s.W['emb.weight'].T

    def embed(s, ids):
        """تمثيل نص: متوسط الحالات الخفية المطبَّعة على كل المواضع (d,). يعيد ضبط الذاكرة قبل التمرير."""
        s.reset(); return _rms(s._run(ids), s.W['nf.w']).mean(0)

    def greedy(s, ids, max_new, eos):
        s.reset(); lg = s.feed(ids); out = []
        for _ in range(max_new):
            nx = int(lg.argmax())
            if nx == eos or s.pos >= s.T: break
            out.append(nx); lg = s.feed([nx])
        return out
