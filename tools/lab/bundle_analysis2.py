# تتمة القياس: مفتاح رموز المعاجم، ملخص الأوزان وأداة الجذر، والكتب الناقصة عندنا بحسب التصنيف.
import os, re, json, subprocess, shutil, collections
from huggingface_hub import hf_hub_download
tok = os.environ.get('HF_TOKEN')
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=tok)
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); subprocess.run(['7z', 'x', '-y', '-o' + out, p], capture_output=True)
B = out + '/full_bundle_plain/'
js = open(B + 'lexicon_harvest.js', encoding='utf-8').read().split('\n')
print('== مفتاح المعاجم ==')
for i, l in enumerate(js):
    if re.search(r"\[\s*'\d+'\s*,\s*'[^']+'\s*,\s*'[a-z_]+'", l) or re.search(r"id:\s*'\d+',\s*code:", l): print(l.strip()[:200])
print('== الأوزان ==')
pb = open(B + 'patterns_builder.js', encoding='utf-8').read()
print('أسطر', pb.count('\n'), 'تصدير:', re.findall(r'module\.exports[^;]*;', pb)[:2], 'writeFile:', re.findall(r"writeFileSync\([^)]*\)", pb)[:3])
r = subprocess.run(['node', '-e', "const m=require('" + B + "patterns_builder.js');const k=Object.keys(m);console.log(k.join(','));for(const x of k){const v=m[x];console.log(x,Array.isArray(v)?v.length:typeof v==='object'?Object.keys(v).length:typeof v);}"], capture_output=True, text=True, cwd=B)
print((r.stdout + r.stderr)[:1500])
print('== أداة الجذر ==')
mm = open(B + 'morph_matcher.js', encoding='utf-8').read(); print('\n'.join(mm.split('\n')[-28:])[:2200])
test = r"""
const {buildRootMatcher}=require('./morph_matcher');const fs=require('fs');
const roots=new Set(fs.readFileSync('lexicon_roots.jsonl','utf8').split('\n').filter(Boolean).map(l=>JSON.parse(l).r));
const m=buildRootMatcher(roots);console.log('نوع',typeof m,typeof m==='object'?Object.keys(m).join(','):'');
const f=typeof m==='function'?m:(m.match||m.findRoot||m.root||m.get||Object.values(m).find(x=>typeof x==='function'));
const T=[['ميزان','وزن'],['قال','قول'],['استقامة','قوم'],['دعا','دعو'],['سماء','سمو'],['اتصل','وصل'],['اتقى','وقي'],['اتخذ','اخذ'],['اضطرب','ضرب'],['مستشارون','شور'],['كاتبون','كتب'],['المكتبة','كتب'],['يستغفرون','غفر'],['والمسلمون','سلم'],['فاستسقيناهم','سقي'],['مدد','مدد'],['استمد','مدد'],['وجدنا','وجد'],['علماء','علم'],['أكاتبكم','كتب']];
let ok=0;for(const [w,r] of T){let g;try{g=f(w);}catch(e){g='ERR '+e.message}const gs=Array.isArray(g)?g.join('|'):(g&&typeof g==='object'?JSON.stringify(g):String(g));const nz=s=>s.replace(/[أإآ]/g,'ا');const good=nz(gs).includes(nz(r));ok+=good;console.log(w,'->',gs.slice(0,80),'مطلوب',r,good?'OK':'NO');}
console.log('صحيح',ok,'من',T.length);
"""
open(B + 't.js', 'w').write(test)
r = subprocess.run(['node', 't.js'], capture_output=True, text=True, cwd=B); print((r.stdout + r.stderr)[:3000])
print('== الناقص بحسب التصنيف ==')
rows = [l.rstrip('\n').split('\t') for l in open(B + 'catalog.tsv', encoding='utf-8')]
have = set()
for nm in ['fiqh', 'hadith', 'lugha', 'rijal', 'tafsir']:
    bk = json.load(open(hf_hub_download('kaledgmal/nawa-corpus', f'books_{nm}.json', repo_type='dataset', token=tok), encoding='utf-8'))
    have |= {m.group(1).lstrip('0') for b in bk for m in [re.search(r'Shamela0*(\d+)', b['uri'])] if m}
tot = collections.Counter(); got = collections.Counter(); pages = collections.defaultdict(int)
for r_ in rows:
    c = re.sub(r'\s*-\s*مرقم آليا', '', r_[3]); tot[c] += 1
    if r_[0].lstrip('0') in have: got[c] += 1
for c, k in tot.most_common(45): print(f'{c}: {k} عندنا {got[c]} ناقص {k - got[c]}')
print('الأعمدة الأخيرة (عيّنة):', rows[:3], 'مجموع العمود 6 (مقدّر صفحات؟):', sum(int(r_[5]) for r_ in rows if r_[5].isdigit()))
