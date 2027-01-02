# يبني بيانات SFT «سؤال ← برنامج أداة» ليتعلّمها نموذج نواة نفسه (١٠٩م) لا المحلّل الصغير فقط: المخرج parser/program_sft.jsonl (تدريب) وparser/program_sft_held.jsonl (محجوز بالكيان: قوالب مرئية/محجوبة/أسلوب مولَّد). لا يُضاف إلى DEFAULT_EXTRA هنا؛ الدمج قرار لاحق بعد قياس أثره على بوابات السلّم.
import collections, json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import parser_data as P, tool_exec as X
QTAG, ATAG = '<|سؤال|>', '<|جواب|>'
def example(q, prog, split=None):
    d = dict(task='program', shard='program', text=QTAG + '\n' + q + '\n' + ATAG + '\n' + prog)
    if split: d['split'] = split
    return d
def build(E, cap=40000, seed=5):
    tr, ts, tu, tg = P.make(E, per_entity=6, extra=True, gen=True, with_gen_test=True)
    rr = random.Random(seed); rr.shuffle(tr); tr = tr[:cap]
    for q, g, t in tr + ts + tu + tg: X.parse_program(g)   # كل مرجع برنامج صالح النحو
    held = [example(q, g, s) for s, S in (('مرئية', ts), ('محجوبة', tu), ('أسلوب_محجوز', tg)) for q, g, _ in S]
    return [example(q, g) for q, g, _ in tr], held
if __name__ == '__main__':
    from huggingface_hub import hf_hub_download, HfApi
    TK = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; a = HfApi(token=TK)
    if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
    OUT = '/tmp/ps'; os.makedirs(OUT, exist_ok=True)
    def rows(fp):
        for ln in open(hf_hub_download(R, fp, repo_type='dataset', token=TK, local_dir=OUT), encoding='utf8'):
            try: yield json.loads(ln)
            except Exception: pass
    ents = collections.defaultdict(set)
    for r in rows('narrators/narrator_index.jsonl'):
        if r.get('short') and len(r['short']) <= 70 and (r.get('rank') or r.get('rel')): ents['حال_الراوي'].add((r['short'],)); ents['أقوال_النقاد'].add((r['short'],))
    for fp in ('musnad/takhrij_sft.jsonl', 'musnad/takhrij_sft_held.jsonl'):
        for r in rows(fp):
            m = re.search(r'خرّج الحديث:.*?«([^»]+)»', r['text'].split('\n' + ATAG)[0], re.S)
            if m and len(m.group(1).split()) >= 5: ents['تخريج'].add((' '.join(m.group(1).split()[:14]),))
    for fp in ('lexicon/lexicon_sft.jsonl', 'lexicon/lexicon_sft_held.jsonl'):
        for r in rows(fp):
            m = re.search(r'ما ورد في «(.+?)» في مادة \((.+?)\)؟', r['text'])
            if m and len(m.group(2)) <= 12: ents['معجم'].add((m.group(1), m.group(2)))
    E = {k: sorted(v) for k, v in ents.items()}; print('كيانات', {k: len(v) for k, v in E.items()}, flush=True)
    tr, held = build(E)
    for name, L in (('program_sft.jsonl', tr), ('program_sft_held.jsonl', held)):
        fp = OUT + '/' + name
        with open(fp, 'w', encoding='utf-8') as f:
            for x in L: f.write(json.dumps(x, ensure_ascii=False) + '\n')
        a.upload_file(path_or_fileobj=fp, path_in_repo='parser/' + name, repo_id=R, repo_type='dataset'); print('رُفع', name, len(L), os.path.getsize(fp), flush=True)
    print(tr[0]['text']); print(held[0]['text'], '|', held[0]['split'])
