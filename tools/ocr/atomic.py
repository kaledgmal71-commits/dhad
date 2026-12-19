# ترميز الحرف العربي المشكَّل بنقطة واحدة (PUA) ومجموعة الفئات لقارئ الأسطر: كل «حرف + علاماته» فئة واحدة، فيتوافق مع محاذاة CTC (الحرف وعلاماته في عمود واحد).
# منقول من tools/atomic_ar.js بالجدول نفسه (٣٧ حرفًا × ١٣ تركيبة = ٤٨١). decode(encode(s)) == NFC(s).
import unicodedata
BASES = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي' + 'ءأإؤئآىةٱ'
MS = ['َ', 'ُ', 'ِ', 'ْ', 'َّ', 'ُّ', 'ِّ', 'ً', 'ٌ', 'ٍ', 'ًّ', 'ٌّ', 'ٍّ']
CCC = {'ً': 27, 'ٌ': 28, 'ٍ': 29, 'َ': 30, 'ُ': 31, 'ِ': 32, 'ّ': 33, 'ْ': 34}
T, R = {}, {}
_n = 0xE000
for _b in BASES:
    for _m in MS:
        _c = chr(_n); _n += 1; T[_b + _m] = _c; R[_c] = _b + _m
def enc(text):
    c = list(unicodedata.normalize('NFC', text)); o = []; i = 0
    while i < len(c):
        if c[i] in BASES:
            j = i + 1; ms = ''
            while j < len(c) and c[j] in CCC: ms += c[j]; j += 1
            k = c[i] + ''.join(sorted(ms, key=lambda x: CCC[x]))
            if ms and k in T: o.append(T[k]); i = j; continue
        o.append(c[i]); i += 1
    return ''.join(o)
def dec(text): return unicodedata.normalize('NFC', ''.join(R.get(ch, ch) for ch in text))
PUNCT = ' .,:;!?()[]{}-"\'«»/|*%،؛؟…0123456789٠١٢٣٤٥٦٧٨٩﴾﴿۝ٰ'
CHARS = ['<blank>'] + sorted(R) + list(BASES) + sorted(CCC) + list(PUNCT)
IDX = {c: i for i, c in enumerate(CHARS)}
def encode_ids(text):
    """يُرجع قائمة فئات، أو None إن كان في النص ما ليس في المجموعة (فيُستبعد السطر)."""
    out = []
    for ch in enc(text):
        if ch not in IDX: return None
        out.append(IDX[ch])
    return out
def decode_ids(ids): return dec(''.join(CHARS[i] for i in ids if i > 0))
