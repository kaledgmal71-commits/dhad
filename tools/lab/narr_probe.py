# يفحص narrators.jsonl (Shamela4_Full_DB/_meta) عن أشهر الرواة المفقودين من جدول rawi_hukm: هل هم في المصدر؟ وأي شرط في narrators_build يُسقطهم (تكرار الاسم، غياب الرتبة، طول الاسم)؟
import collections, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lm'))
from huggingface_hub import hf_hub_download
import narrators_build as N
src = hf_hub_download('AuthenticIlm/Shamela4_Full_DB', '_meta/narrators.jsonl', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
recs = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
print('سجلات', len(recs), '| مفاتيح سجل:', sorted(recs[0].keys()))
names = collections.Counter(N.clean(r.get('long_name')) for r in recs)
def why(r):
    nm = N.clean(r.get('long_name')); s = N.summary(r)
    if not nm: return 'بلا اسم'
    if names[nm] > 1: return 'اسم مكرَّر ×%d' % names[nm]
    if len(nm.split()) > 25: return 'اسم طويل'
    return 'مقبول' if N.hukm(s) else 'بلا رتبة عند ابن حجر (مفاتيح الملخص: %s)' % ','.join(list(s)[:6])
c = collections.Counter(why(r).split(' (')[0].split(' ×')[0] for r in recs); print('\nأسباب الاستبعاد/القبول:', dict(c))
for pat in ('هريرة', 'جابر بن عبد الله', 'عبد الله بن مسعود', 'سعيد الخدري', 'ثابت بن أسلم', 'سعيد بن أبي سعيد', 'محمد بن سيرين', 'عكرمة مولى'):
    hit = [r for r in recs if re.search(pat, N.clean(r.get('long_name')) or '') or re.search(pat, N.clean(r.get('name') or ''))]
    print('\n##', pat, len(hit))
    for r in hit[:4]: print('   ', str(r.get('id')), '|', N.clean(r.get('long_name'))[:70], '|', why(r)[:90])
tot = sum(1 for r in recs if why(r).startswith('مقبول')); print('\nمقبول (rawi_hukm):', tot)
dup = [(nm, k) for nm, k in names.most_common(25) if k > 1]; print('\nأكثر الأسماء تكرارًا:', dup[:15])
