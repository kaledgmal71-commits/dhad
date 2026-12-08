# تجربة ١٠: هل التجزئة الصرفية (لواصق + جذع) تتفوق على BPE بميزانية مفردات متساوية؟ مقياس: بت/حرف لنموذج ثنائيات مُنعَّم على محجوز.
# المنهج مسجَّل سلفًا: الفرضية تُقبل إن قلّ bpc بنسبة ≥٣٪ عند المفردات نفسها (١٦ ألفًا) أو نقصت الخصوبة ≥١٥٪ مع bpc غير أسوأ.
import os, re, sys, gzip, json, math, random, collections
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
fs = sorted(f for f in api.list_repo_files('kaledgmal/nawa-data', repo_type='dataset') if f.startswith('prep/') and f.endswith('.jsonl.gz'))
random.seed(7); random.shuffle(fs); LIM = int(os.environ.get('CHARS', 30_000_000)); texts = []; n = 0
for f in fs:
    p = hf_hub_download('kaledgmal/nawa-data', f, repo_type='dataset', token=T, local_dir='/tmp/nd')
    for ln in gzip.open(p, 'rt', encoding='utf8'):
        try: r = json.loads(ln); t = r.get('text') or r.get('content') or ''
        except Exception: continue
        if t: texts.append(t); n += len(t)
        if n >= LIM: break
    if n >= LIM: break
MARK = re.compile('[ً-ْـٰ]'); WORD = re.compile('[ء-يٱ]+')
def words(t): return WORD.findall(MARK.sub('', t))
random.shuffle(texts); cut = int(len(texts) * .95); tr, te = texts[:cut], texts[cut:]
trw = [w for t in tr for w in words(t)]; tew = [w for t in te for w in words(t)]
chars_te = sum(len(w) + 1 for w in tew)
wc = collections.Counter(trw); print('كلمات التدريب', len(trw), 'مفرداتها', len(wc), 'كلمات الاختبار', len(tew), flush=True)
PRE = ['وال', 'فال', 'بال', 'كال', 'لل', 'ال', 'و', 'ف', 'ب', 'ك', 'ل', 'س']; SUF = ['هما', 'ها', 'هم', 'هن', 'كم', 'كن', 'نا', 'ني', 'ه', 'ك', 'ي']
def morph_split(w, lex, mn=40):
    """تقسيم مسنود بالمتن: يُقطع اللاصق إن كان الجذع المتبقي مشهودًا بتكرار ≥ mn (معجم مغلق من المتن لا قواعد عمياء)."""
    pre = ''; suf = ''; s = w
    for p in PRE:
        if s.startswith(p) and len(s) - len(p) >= 2 and lex.get(s[len(p):], 0) >= mn: pre = p; s = s[len(p):]; break
    for q in SUF:
        if s.endswith(q) and len(s) - len(q) >= 2 and lex.get(s[:-len(q)], 0) >= mn: suf = q; s = s[:-len(q)]; break
    return [x for x in (pre and '+' + pre, s, suf and suf + '+') if x]
def bpe_vocab(counts, V):
    from tokenizers import Tokenizer, models, trainers, pre_tokenizers
    tk = Tokenizer(models.BPE(unk_token='?')); tk.pre_tokenizer = pre_tokenizers.Whitespace()
    tk.train_from_iterator((' '.join([w] * 1) for w in counts), trainers.BpeTrainer(vocab_size=V, special_tokens=['?'], initial_alphabet=[chr(c) for c in range(0x621, 0x64b)] + ['ٱ']))
    return tk
def bigram_bpc(seqs_tr, seqs_te, chars, V):
    uni = collections.Counter(); bi = collections.Counter(); ctx = collections.Counter()
    for s in seqs_tr:
        p = '<s>'
        for x in s: uni[x] += 1; bi[(p, x)] += 1; ctx[p] += 1; p = x
    N = sum(uni.values()); bits = 0.; l2 = .6; k = 1e-3; oov = 0
    for s in seqs_te:
        p = '<s>'
        for x in s:
            pu = (uni.get(x, 0) + k) / (N + k * (V + 1)); pb = bi.get((p, x), 0) / ctx[p] if ctx.get(p) else 0
            bits -= math.log2(l2 * pb + (1 - l2) * pu); p = x
            if x not in uni: oov += 1
    return bits / chars, oov
def seqs(tokfn, ws, tw=40):   # جملة = تتابع الكلمات في النص
    return [tokfn(w) for w in ws]
res = {}
for V in (8000, 16000, 32000):
    tk = bpe_vocab(wc, V); enc = lambda w: tk.encode(w).tokens
    tr_ids = [enc(w) for w in trw[:3_000_000]]; te_ids = [enc(w) for w in tew]
    flat = lambda xs: [t for x in xs for t in x] + []
    a, b = flat(tr_ids), flat(te_ids); bp, oov = bigram_bpc([a], [b], chars_te, V)
    res['bpe%d' % V] = dict(tokens_per_word=round(len(b) / len(tew), 3), bpc=round(bp, 4), oov=oov, vocab=V)
    print('bpe', V, res['bpe%d' % V], flush=True)
# صرفي: المفردات = أكثر V وحدة شيوعًا بعد التقسيم، والباقي يُرجَع إلى حروف (احتياط)
for V in (8000, 16000, 32000):
    pieces = collections.Counter(); 
    for w, c in wc.items():
        for x in morph_split(w, wc): pieces[x] += c
    keep = {x for x, _ in pieces.most_common(V - 40)}
    def enc(w):
        out = []
        for x in morph_split(w, wc):
            out += [x] if x in keep else list(x.strip('+'))
        return out
    a = [t for w in trw[:3_000_000] for t in enc(w)]; b = [t for w in tew for t in enc(w)]
    bp, oov = bigram_bpc([a], [b], chars_te, V)
    res['morph%d' % V] = dict(tokens_per_word=round(len(b) / len(tew), 3), bpc=round(bp, 4), oov=oov, vocab=V)
    print('morph', V, res['morph%d' % V], flush=True)
# هجين: لواصق مسنودة بالمتن ثم BPE على الجذوع (احتياط الجذع النادر BPE لا حروفًا)
for V in (8000, 16000, 32000):
    stems = collections.Counter()
    for w, c in wc.items():
        sp = morph_split(w, wc)
        for x in sp:
            if not x.startswith('+') and not x.endswith('+'): stems[x] += c
    tk = bpe_vocab(stems, V - 40); aff = set(x for w in wc for x in morph_split(w, wc) if x.startswith('+') or x.endswith('+'))
    def enc(w):
        out = []
        for x in morph_split(w, wc): out += [x] if (x.startswith('+') or x.endswith('+')) else tk.encode(x).tokens
        return out
    a = [t for w in trw[:3_000_000] for t in enc(w)]; b = [t for w in tew for t in enc(w)]
    bp, oov = bigram_bpc([a], [b], chars_te, V)
    res['hybrid%d' % V] = dict(tokens_per_word=round(len(b) / len(tew), 3), bpc=round(bp, 4), oov=oov, vocab=V)
    print('hybrid', V, res['hybrid%d' % V], flush=True)
out = '/tmp/morph-tok.json'; json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
print('نتيجة التجربة ١٠', json.dumps(res, ensure_ascii=False))
