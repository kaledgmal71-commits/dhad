# تجربة ١١أ: تغطية محلّلنا الصرفي لكلمات المتن الحقيقي (المشكولة منها): كم نسبة الأنواع والتكرارات التي تُحلَّل؟ وكم نسبة المتن المشكول أصلًا؟
import os, re, gzip, json, random, subprocess, collections
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
fs = sorted(f for f in api.list_repo_files('kaledgmal/nawa-data', repo_type='dataset') if f.startswith('prep/') and f.endswith('.jsonl.gz'))
random.seed(11); random.shuffle(fs); texts = []; n = 0
for f in fs[:12]:
    p = hf_hub_download('kaledgmal/nawa-data', f, repo_type='dataset', token=T, local_dir='/tmp/nd')
    for ln in gzip.open(p, 'rt', encoding='utf8'):
        try: r = json.loads(ln); t = r.get('text') or r.get('content') or ''
        except Exception: continue
        texts.append(t); n += len(t)
        if n > 6_000_000: break
    if n > 6_000_000: break
W = re.compile('[ء-يٱ][ً-ْٰ]*[ء-يٱً-ْٰ]*'); D = re.compile('[ً-ْ]')
allw = [w for t in texts for w in re.findall('[ء-يٱً-ْٰ]+', t)]
def full(w):   # مشكولة تامًّا: لكل حرف غير مدّ علامة (الألف والواو والياء قد تكون مدًّا بلا علامة)
    b = D.sub('', w); need = len([c for c in b if c not in 'اوىيٱ']); return len(D.findall(w)) >= max(1, need - 1)
voc = [w for w in allw if len(D.findall(w)) >= 2 and full(w)]
print('كلمات', len(allw), 'مشكولة (≥ثلث الحروف)', len(voc), round(len(voc) / max(1, len(allw)), 3), flush=True)
c = collections.Counter(voc); top = c.most_common(40000)
json.dump([w for w, _ in top], open('/tmp/words.json', 'w'), ensure_ascii=False)
out = subprocess.run(['node', 'tools/lab/morph_cover.js', '/tmp/words.json'], capture_output=True, text=True); print(out.stdout[-1500:], out.stderr[-500:])
res = json.loads(out.stdout.strip().splitlines()[-1]); ok = set(res['ok']); tot = sum(v for _, v in top)
R = dict(words=len(allw), vocalized=len(voc), types=len(top), type_cov=round(len(ok) / len(top), 4), token_cov=round(sum(v for w, v in top if w in ok) / tot, 4), unambiguous=res['single'])
print('نتيجة التجربة ١١أ', json.dumps(R, ensure_ascii=False)); json.dump(dict(R, misses=[w for w, _ in top if w not in ok][:300]), open('/tmp/morph-tok.json', 'w'), ensure_ascii=False, indent=1)
