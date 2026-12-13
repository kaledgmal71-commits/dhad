# يبني مجموعة ذهبية (كلمة → جذر) من عناوين القاموس المحيط في الحزمة ثم يقيس أداة الجذر عليها: تغطية ودقة بحسب نوع الجذر.
import os, re, json, random, subprocess, shutil, collections
from huggingface_hub import hf_hub_download, HfApi
tok = os.environ.get('HF_TOKEN')
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=tok)
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); subprocess.run(['7z', 'x', '-y', '-o' + out, p], capture_output=True)
B = out + '/full_bundle_plain/'
DIA = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭ]')
H = lambda s: re.sub(r'[أإآؤئء]', 'ء', s).replace('ى', 'ي')
def clean(w): return H(DIA.sub('', w)).replace('ـ', '')
WEAK = set('وياء')
def valid(word, root):
    w = clean(word); w = w[2:] if w.startswith('ال') and len(w) > 4 else w
    r = clean(root); i = 0
    for ch in r:
        j = w.find(ch, i)
        if j >= 0: i = j + 1
        elif ch not in WEAK: return False
    return True
def klass(r):
    r = clean(r)
    if len(r) > 3: return 'رباعي+'
    if r[0] == 'ء' or 'ء' in r: return 'مهموز'
    if r[1] == r[2]: return 'مضعّف'
    if r[0] in 'وي' and r[2] in 'وي': return 'لفيف'
    if r[0] in 'وي': return 'مثال'
    if r[1] in 'وي': return 'أجوف'
    if r[2] in 'وي': return 'ناقص'
    return 'سالم'
gold = []; seen = set(); raw = 0
for l in open(B + 'lexicon_roots.jsonl', encoding='utf-8'):
    o = json.loads(l); t = o['texts'].get('قم')
    if not t: continue
    for m in re.finditer(r'(?m)^•\s*([^\s،,:()؛]+)', t):
        raw += 1; w = m.group(1); wc = clean(w)
        if len(wc) < 3 or not re.fullmatch(r'[ء-ي]+', wc): continue
        if not valid(w, o['r']) or (wc, o['r']) in seen: continue
        seen.add((wc, o['r'])); gold.append({'w': wc, 'r': clean(o['r']), 'c': klass(o['r'])})
print('عناوين خام', raw, 'ذهبية صالحة', len(gold), 'بحسب النوع', dict(collections.Counter(g['c'] for g in gold)))
random.seed(7); random.shuffle(gold); S = gold[:4000]
open(B + 'in.json', 'w').write(json.dumps([g['w'] for g in S], ensure_ascii=False))
js = r"""
const {buildRootMatcher}=require('./morph_matcher');const fs=require('fs');
const roots=new Set(fs.readFileSync('lexicon_roots.jsonl','utf8').split('\n').filter(Boolean).map(l=>JSON.parse(l).r));
const m=buildRootMatcher(roots);const W=JSON.parse(fs.readFileSync('in.json','utf8'));
fs.writeFileSync('out.json',JSON.stringify(W.map(w=>{try{return m.matchWord(w)}catch(e){return null}})));"""
open(B + 'run.js', 'w').write(js)
src = open(B + 'morph_matcher.js', encoding='utf-8').read()
assert 'for (const pre of PROCLITICS)' in src
open(B + 'morph_matcher_b.js', 'w', encoding='utf-8').write(src.replace('for (const pre of PROCLITICS)', 'for (const pre of [...PROCLITICS].sort((a, b) => b.length - a.length))'))
open(B + 'run_b.js', 'w').write(js.replace("./morph_matcher'", "./morph_matcher_b'").replace("'out.json'", "'out_b.json'"))
subprocess.run(['node', 'run.js'], capture_output=True, text=True, cwd=B); r = subprocess.run(['node', 'run_b.js'], capture_output=True, text=True, cwd=B); print(r.stderr[:500])
PB = json.load(open(B + 'out_b.json', encoding='utf-8'))
cb = collections.Counter(); ab = collections.Counter()
for g, pr in zip(S, PB):
    if pr is None: continue
    ab[g['c']] += 1; ab['كل'] += 1
    if clean(pr) == g['r']: cb[g['c']] += 1; cb['كل'] += 1
print('نسخة «أطول سابقة أولًا» (نوع | دقة كلية):', {k: f'{cb[k]/max(1,sum(1 for g in S if g["c"]==k) if k!="كل" else len(S)):.1%}' for k in ['كل','سالم','مهموز','مثال','أجوف','رباعي+']})
P = json.load(open(B + 'out.json', encoding='utf-8'))
tot = collections.Counter(); ans = collections.Counter(); cor = collections.Counter(); errs = []
for g, pr in zip(S, P):
    tot[g['c']] += 1; tot['كل'] += 1
    if pr is None: continue
    ans[g['c']] += 1; ans['كل'] += 1
    if clean(pr) == g['r']: cor[g['c']] += 1; cor['كل'] += 1
    elif len(errs) < 40: errs.append((g['w'], g['r'], pr))
print('نوع | عدد | تغطية | دقة عند الإجابة | دقة كلية')
for k in ['كل', 'سالم', 'مهموز', 'مضعّف', 'مثال', 'أجوف', 'ناقص', 'لفيف', 'رباعي+']:
    if tot[k]: print(f'{k} | {tot[k]} | {ans[k]/tot[k]:.1%} | {cor[k]/max(1,ans[k]):.1%} | {cor[k]/tot[k]:.1%}')
print('أخطاء (كلمة، المطلوب، الناتج):'); [print('  ', e) for e in errs]
try:
    json.dump(gold, open('/tmp/gold_roots.json', 'w', encoding='utf-8'), ensure_ascii=False)
    HfApi(token=tok).upload_file(path_or_fileobj='/tmp/gold_roots.json', path_in_repo='bundle-derived/gold_roots.json', repo_id='kaledgmal/nawa-data', repo_type='dataset', commit_message='مجموعة ذهبية: كلمة → جذر من القاموس المحيط (' + str(len(gold)) + ')')
    print('رُفعت المجموعة الذهبية', len(gold))
except Exception as e: print('تعذّر الرفع', repr(e)[:200])
