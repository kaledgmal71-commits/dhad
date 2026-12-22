# معالجة نصوص محطة البيانات: تطبيع ← جودة ← إزالة تكرار. دوال صرفة بلا شبكة (تُختبر بـtest_process.py).
import re, hashlib, unicodedata, zlib

_ZW = re.compile('[​-‏‪-‮⁠-⁤﻿]')   # أحرف صفرية الطول واتجاه
_CTL = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_WS = re.compile(r'[ \t ]+')
_URL = re.compile(r'https?://\S+|www\.\S+')


def normalize(t):
    """تطبيع غير مُتلِف: NFC، نزع التطويل والأحرف الصفرية والتحكم والروابط، توحيد الفراغ. التشكيل يبقى (مادة للمشكِّل)."""
    t = unicodedata.normalize('NFC', t).replace('ـ', '')
    t = _URL.sub(' ', _ZW.sub('', _CTL.sub('', t)))
    t = '\n'.join(_WS.sub(' ', l).strip() for l in t.replace('\r', '\n').split('\n'))
    return re.sub(r'\n{3,}', '\n\n', t).strip()


def ar_ratio(s):
    L = [c for c in s if c.isalpha()]
    return (sum(1 for c in L if '؀' <= c <= 'ۿ' or 'ݐ' <= c <= 'ݿ') / len(L)) if L else 0.0


def quality(t):
    """(درجة ٠–١، سبب الرفض أو ''): طول، نسبة العربية، تكرار الأسطر، طول الكلمة، نسبة الرموز."""
    if len(t) < 200: return 0.0, 'قصير'
    r = ar_ratio(t)
    if r < 0.6: return r, 'غير عربي'
    ls = [l for l in t.split('\n') if l.strip()]
    rep = 1 - len(set(ls)) / max(1, len(ls)) if len(ls) > 3 else 0.0
    if rep > 0.3: return 0.0, 'تكرار أسطر'
    ws = t.split(); aw = sum(len(w) for w in ws) / max(1, len(ws))
    if not 2.0 <= aw <= 12.0: return 0.0, 'طول كلمة شاذ'
    sym = sum(1 for c in t if not (c.isalnum() or c.isspace() or '؀' <= c <= 'ۿ' or c in '.,:;!?()«»"\'-،؛؟[]/')) / len(t)
    if sym > 0.2: return 0.0, 'رموز'
    return round(r * (1 - rep) * (1 - sym), 4), ''


def doc_hash(t):
    """بصمة ٨ بايت لنص مطبَّع (للتكرار التام عبر التشغيلات)."""
    return hashlib.blake2b(re.sub(r'\W+', '', t).encode('utf8'), digest_size=8).digest()


def _shingles(t, k=5):
    w = t.split()
    return {' '.join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def minhash(t, n=32):
    sh = _shingles(t[:20000])
    return tuple(min(zlib.crc32((str(i) + s).encode('utf8')) for s in sh) for i in range(n))


class Dedup:
    """تكرار تام (بصمة وثيقة، مستمر عبر التشغيلات) + تكرار شبه تام داخل التشغيل (MinHash/LSH بأربع شرائح × ٨)."""
    def __init__(self, seen=None):
        self.seen = set(seen or ()); self.new = []; self.bands = [{} for _ in range(4)]; self.exact = 0; self.near = 0

    def add(self, t):
        h = doc_hash(t)
        if h in self.seen: self.exact += 1; return False
        if len(t) > 1500:
            mh = minhash(t); keys = [mh[i * 8:(i + 1) * 8] for i in range(4)]
            if any(k in self.bands[i] for i, k in enumerate(keys)): self.near += 1; return False
            for i, k in enumerate(keys): self.bands[i][k] = 1
        self.seen.add(h); self.new.append(h); return True


def _gate():
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import domain_gate; return domain_gate


def process(docs, dedup, min_q=0.5, serve=None):
    """مولِّد: (نص مقبول، درجة) ويحدّث إحصاءً. docs: نصوص خام."""
    st = {'in': 0, 'out': 0, 'chars_in': 0, 'chars_out': 0, 'rej': {}}
    out = []
    for raw in docs:
        st['in'] += 1; st['chars_in'] += len(raw or '')
        t = normalize(raw or ''); q, why = quality(t)
        if not why and q < min_q: why = 'درجة'
        if not why and serve and serve != 'domain': why = _gate().passes(t, serve)[1]   # بوابة التخصص (حدّها ما قيس في domain_probe)
        if not why and not dedup.add(t): why = 'مكرر'
        if why: st['rej'][why] = st['rej'].get(why, 0) + 1; continue
        st['out'] += 1; st['chars_out'] += len(t); out.append({'text': t, 'q': q})
    st['exact_dup'] = dedup.exact; st['near_dup'] = dedup.near
    return out, st
