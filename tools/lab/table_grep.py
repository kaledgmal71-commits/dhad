# يفتّش جدول الرواة (أسئلة rawi_hukm) عن أشهر الأسماء التي لم تُحلّ في ط١٤، ليُعرف شكل اسمها في الجدول إن وُجد (كنية؟ اسم كامل؟ أم غائب أصلًا).
import json, os, re, sys
from huggingface_hub import hf_hub_download
TK = os.environ.get('HF_TOKEN'); OUT = '/tmp/tg'; os.makedirs(OUT, exist_ok=True)
rows = []
for fp in ('narrators/narrators_sft.jsonl', 'narrators/narrators_sft_held.jsonl'):
    for ln in open(hf_hub_download('kaledgmal/nawa-books-private', fp, repo_type='dataset', token=TK, local_dir=OUT), encoding='utf8'):
        try: r = json.loads(ln)
        except Exception: continue
        if r.get('task') == 'rawi_hukm':
            m = re.search(r'ما حال الراوي (.+?)؟\n<\|جواب\|>\n(.*)$', r['text'], re.S)
            if m: rows.append((m.group(1), m.group(2)))
print('سجلات', len(rows))
for pat in ('هريرة', 'جابر بن عبد', 'ابن مسعود|عبد الله بن مسعود', 'سعيد الخدري', 'البناني', 'سيرين', 'الزبير', 'صالح السمان', 'عكرمة', 'الحسن البصري|الحسن بن أبي الحسن', 'المقبري', 'عائشة', 'أنس بن مالك', 'عمر بن الخطاب', 'ابن عباس|عبد الله بن عباس'):
    hit = [q for q, a in rows if re.search(pat, q)]
    print('\n##', pat, len(hit)); [print('   ', h[:120]) for h in hit[:5]]
sah = sum(1 for q, a in rows if 'صحابي' in a[:120]); print('\nسجلات رتبتها صحابي', sah)
print('مثال سجل صحابي:', next(((q, a[:120]) for q, a in rows if 'صحابي' in a[:120]), None))
