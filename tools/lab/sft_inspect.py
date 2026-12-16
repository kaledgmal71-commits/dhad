# يفحص nawa-sft: توزيع المهام، وهل الجواب مقتطع حرفيًّا من المصادر (مهمة نسخ) أم لا، والتكرار، لتفسير خسارة الضبط القريبة من الصفر.
import os, json, re, collections, hashlib
from huggingface_hub import hf_hub_download as H
p = H('kaledgmal/nawa-sft', 'sft.jsonl', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
N = 40000; tasks = collections.Counter(); shard = collections.Counter(); inside = collections.defaultdict(lambda: [0, 0]); alen = []; seen = set(); dup = 0; ans_in_q = 0
for i, ln in enumerate(open(p, encoding='utf8')):
    if i >= N: break
    r = json.loads(ln); t = r['text']; tasks[r['task']] += 1; shard[r['shard']] += 1
    if '<|جواب|>' not in t: continue
    src, rest = t.split('<|سؤال|>', 1) if '<|سؤال|>' in t else (t, '')
    q, a = rest.split('<|جواب|>', 1)
    a = a.strip(); body = re.sub(r'\s*—\s*\[[\d, ]+\]\s*$', '', a).strip().strip('«»').strip()
    alen.append(len(body)); inside[r['task']][1] += 1
    if body and body in src: inside[r['task']][0] += 1
    if body and body in q: ans_in_q += 1
    h = hashlib.md5(t.encode()).hexdigest()
    if h in seen: dup += 1
    seen.add(h)
print('عيّنة', i, 'سطر | مهام', dict(tasks), '| أقسام', dict(shard), flush=True)
for k, (a, b) in inside.items(): print('مهمة %-12s الجواب مقتطع حرفيًّا من المصادر: %d/%d = %.1f%%' % (k, a, b, 100 * a / max(b, 1)), flush=True)
import statistics as S
print('طول الجواب: وسيط', S.median(alen), 'أقصى', max(alen), '| جواب مكرّر في السؤال', ans_in_q, '| أسطر مكرّرة', dup, flush=True)
