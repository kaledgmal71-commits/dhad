# فهرس الرواة الكامل من narrators.jsonl (Shamela4_Full_DB/_meta): كل السجلات (١٨٬٩٨٩) بلا مرشّح طول الاسم ولا التكرار ولا وجود رتبة ابن حجر. الأسماء المستعملة في الأسانيد هي short_name وقطع long_name.
# المخرج: narrators/narrator_index.jsonl في المستودع الخاص فقط. كل سجل: id، short، long، aliases (رموز مطبَّعة)، tab/rank/death/kunya/nasab، rel (علاقات الراوي: شيوخ وتلاميذ) — نص خام للمطابقة لاحقًا.
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lm'))
import isnad_lib as I, narrators_build as N
def record(r):
    s = N.summary(r); sh = N.clean(r.get('short_name')); lg = N.clean(r.get('long_name'))
    al, seen = [], set()
    for nm in (sh, lg):
        for a in I._aliases(nm):
            if tuple(a) not in seen: seen.add(tuple(a)); al.append(a)
    if not al and sh: al = [I.kun(I.V.norm(sh).split(' '))]
    return dict(id=r.get('id'), short=sh, long=lg[:300], aliases=al[:12], tab=I.TAB.get(I.V.norm(s.get('طبقة رواة التقريب', ''))) if s.get('طبقة رواة التقريب') else None,
                rank=s.get('الرتبة عند ابن حجر') or None, tab_name=s.get('طبقة رواة التقريب') or None, death_raw=s.get('تاريخ الوفاة') or None, death=(int(m.group(1)) if (m := re.search(r'(\d+)', s.get('تاريخ الوفاة', ''))) else None), kunya=s.get('الكنية') or None, nasab=(s.get('النسب') or '')[:120] or None, rel=(s.get('علاقات الراوي') or '')[:700] or None)
if __name__ == '__main__':
    from huggingface_hub import hf_hub_download, HfApi
    T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; a = HfApi(token=T)
    if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
    src = hf_hub_download('AuthenticIlm/Shamela4_Full_DB', '_meta/narrators.jsonl', repo_type='dataset', token=T)
    recs = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]; out = [record(r) for r in recs]
    os.makedirs('/tmp/ni', exist_ok=True); fp = '/tmp/ni/narrator_index.jsonl'
    with open(fp, 'w', encoding='utf-8') as f:
        for x in out: f.write(json.dumps(x, ensure_ascii=False) + '\n')
    print('سجلات', len(out), '| بلا أسماء', sum(not x['aliases'] for x in out), '| برتبة', sum(bool(x['rank']) for x in out), '| بطبقة', sum(x['tab'] is not None for x in out), '| بوفاة', sum(x['death'] is not None for x in out), '| بعلاقات', sum(bool(x['rel']) for x in out), '| حجم', os.path.getsize(fp), flush=True)
    for x in out:
        if x['short'] in ('أبو هريرة', 'عبد الله بن مسعود', 'أبو سعيد الخدري'): print(json.dumps(x, ensure_ascii=False)[:900])
    a.upload_file(path_or_fileobj=fp, path_in_repo='narrators/narrator_index.jsonl', repo_id=R, repo_type='dataset'); print('رُفع narrators/narrator_index.jsonl', flush=True)
