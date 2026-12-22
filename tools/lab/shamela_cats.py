# يعدّ الكتب وحجمها لكل تصنيف في Shamela4_Full_DB (قراءة فقط) ليحدّد ما ينقص مكتبتنا من الأصول والقواعد والفتاوى والمنطق.
import os, collections
from huggingface_hub import HfApi
a = HfApi(token=os.environ.get('HF_TOKEN')); R = 'AuthenticIlm/Shamela4_Full_DB'
cnt = collections.defaultdict(lambda: [set(), 0])
for f in a.list_repo_tree(R, repo_type='dataset', recursive=True):
    p = getattr(f, 'path', '')
    if not hasattr(f, 'size') or p.startswith('_meta') or '/' not in p: continue
    parts = p.split('/'); cat = parts[0]
    if len(parts) >= 2: cnt[cat][0].add(parts[1]); cnt[cat][1] += f.size or 0
for cat in sorted(cnt): print('%-48s كتب %5d  حجم %8.1f MB' % (cat, len(cnt[cat][0]), cnt[cat][1] / 1e6), flush=True)
