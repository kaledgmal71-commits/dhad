# تجربة ١٢: هل يفتّت مجزّئنا الفعلي الكلمة المشكولة؟ ByteLevel بتعبير GPT-2 الافتراضي لا يعدّ الحركات (\p{M}) حروفًا فيقسم عند كل حركة.
# تقيس على نصوص المعاجم المشكولة المحجوزة بالجذر، بالإعداد الفعلي لـtrain.py (BPE بايتي): أربع حالات × حجم قاموس:
#   A نص عادي NFC + تعبير افتراضي (الحالي) | B NFC + تعبير يعدّ الحركات جزءًا من الكلمة | C ذري PUA + افتراضي | D ذري + تعبير الكلمة
# المقاييس: رمز لكل حرف عربي، رمز لكل كلمة، بايت لكل رمز، وعكوسية الفك. العتبة المسجَّلة قبل التشغيل: تحسّن ≥ 15% في رمز/حرف يُعدّ فارقًا.
import os, re, sys, json, shutil, subprocess, hashlib, random, unicodedata, time
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders, Regex
HF = os.environ.get('HF_TOKEN')
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=HF)
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
def run(c): return subprocess.run(c, capture_output=True, text=True).returncode == 0
ok = (shutil.which('7z') and run(['7z', 'x', '-y', '-o' + out, p])) or (shutil.which('7zz') and run(['7zz', 'x', '-y', '-o' + out, p])) or (shutil.which('bsdtar') and run(['bsdtar', '-xf', p, '-C', out]))
if not ok:
    subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True); ok = shutil.which('unar') and run(['unar', '-q', '-f', '-o', out, p])
lex = [os.path.join(d, x) for d, _, fs in os.walk(out) for x in fs if x == 'lexicon_roots.jsonl'][0]
DIA = re.compile('[\u064b-\u0652]'); AR = re.compile('[\u0621-\u064a]')
tr, he, seen = [], [], set()
for ln in open(lex, encoding='utf-8'):
    o = json.loads(ln); held = int(hashlib.md5(o['r'].encode()).hexdigest(), 16) % 20 == 0
    for src, txt in o['texts'].items():
        for l in txt.split('\n'):
            l = l.strip()[:400]; n = len(AR.findall(l))
            if n < 25 or len(DIA.findall(l)) / n < 0.6 or l in seen: continue
            seen.add(l); (he if held else tr).append(unicodedata.normalize('NFC', l))
random.Random(1).shuffle(tr); random.Random(2).shuffle(he)
def take(ls, nchar):
    o, n = [], 0
    for l in ls:
        o.append(l); n += len(l)
        if n >= nchar: break
    return o
tr = take(tr, 12_000_000); he = take(he, 1_500_000)
print('أسطر تدريب', len(tr), 'محجوزة', len(he), 'أحرف تدريب', sum(map(len, tr)), flush=True)
# الترميز الذري (منقول من tools/atomic_ar.js)
BASES = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي' + 'ءأإؤئآىةٱ'
MS = ['َ', 'ُ', 'ِ', 'ْ', 'َّ', 'ُّ', 'ِّ', 'ً', 'ٌ', 'ٍ', 'ًّ', 'ٌّ', 'ٍّ']
CCC = {'ً': 27, 'ٌ': 28, 'ٍ': 29, 'َ': 30, 'ُ': 31, 'ِ': 32, 'ّ': 33, 'ْ': 34}
T, R = {}, {}; nx = 0xE000
for b in BASES:
    for m in MS: ch = chr(nx); nx += 1; T[b + m] = ch; R[ch] = b + m
def enc(t):
    c = list(t); o = []; i = 0
    while i < len(c):
        if c[i] in BASES:
            j = i + 1; ms = ''
            while j < len(c) and c[j] in CCC: ms += c[j]; j += 1
            k = c[i] + ''.join(sorted(ms, key=lambda x: CCC[x]))
            if ms and k in T: o.append(T[k]); i = j; continue
        o.append(c[i]); i += 1
    return ''.join(o)
def dec(t): return ''.join(R.get(ch, ch) for ch in t)
WORD = r"[\p{L}\p{M}\x{E000}-\x{F8FF}]"
SPLIT = Regex(" ?" + WORD + "+| ?\\p{N}+| ?[^\\s\\p{L}\\p{M}\\p{N}\\x{E000}-\\x{F8FF}]+|\\s+(?!\\S)|\\s+")
def mk(vocab, texts, custom):
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.Sequence([pre_tokenizers.Split(SPLIT, 'isolated'), pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False)]) if custom else pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator(texts, trainers.BpeTrainer(vocab_size=vocab, special_tokens=['<pad>', '<eos>'], initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    return tok
def measure(tok, texts, atomic):
    nt = nl = nw = nb = 0; bad = 0
    for l in texts:
        e = tok.encode(l); ids = e.ids; nt += len(ids); nw += len(l.split())
        orig = dec(l) if atomic else l
        nl += len(AR.findall(orig)); nb += len(l.encode('utf-8'))
        back = tok.decode(ids)
        if (dec(back) if atomic else back) != orig: bad += 1
    return dict(tok_per_letter=round(nt / nl, 4), tok_per_word=round(nt / nw, 3), bytes_per_tok=round(nb / nt, 3), roundtrip_bad=bad, n=len(texts))
res = {}
for vocab in (8000, 32000):
    for name, atomic, custom in (('A_nfc_default', False, False), ('B_nfc_wordsplit', False, True), ('C_atomic_default', True, False), ('D_atomic_wordsplit', True, True)):
        t0 = time.time(); trn = [enc(l) for l in tr] if atomic else tr; hel = [enc(l) for l in he] if atomic else he
        tok = mk(vocab, trn, custom); r = measure(tok, hel, atomic); r['secs'] = round(time.time() - t0); res[f'{vocab}/{name}'] = r
        print(vocab, name, r, flush=True)
# نص غير مشكول (المعتاد في تدريبنا): نفس المجزّئات على المحجوز بعد حذف الحركات، لإثبات أن الإصلاح لا يضرّ العادي
plain_he = [DIA.sub('', l) for l in he]; plain_tr = [DIA.sub('', l) for l in tr]
for name, custom in (('A_plain_default', False), ('B_plain_wordsplit', True)):
    tok = mk(32000, plain_tr, custom); r = measure(tok, plain_he, False); res[f'32000/{name}'] = r; print(32000, name, r, flush=True)
print('نتيجة التجربة ١٢', json.dumps(res, ensure_ascii=False), flush=True)
