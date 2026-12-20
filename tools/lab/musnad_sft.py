# يحوّل «المسند المصنف المعلل» (من المستودع الخاص) إلى شظية مفهرسة خاصة ثم يبني منها بيانات ضبط الإجابة المسنودة
# (locate/attribute/continue/abstain) بالصيغة نفسها لبقية المكتبة، ويرفع الناتج إلى مستودع خاص فقط. يرفض الرفع إن لم يكن خاصًّا.
import os, sys, json, gzip, re, subprocess, collections, shutil
from huggingface_hub import hf_hub_download, HfApi
T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; PFX = 'shamela4/musnad_musannaf_mualal_5251'
N = int(os.environ.get('N', '12000'))
a = HfApi(token=T)
if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
root = '/tmp/book/b'; shutil.rmtree('/tmp/book', ignore_errors=True); os.makedirs(root)
pg = hf_hub_download(R, PFX + '.pages.jsonl.gz', repo_type='dataset', token=T)
MARK = re.compile(r'⦗[٠-٩0-9]+⦘|\(¬[٠-٩0-9]+\)')   # علامات صفحة وإحالات حواشٍ تحريرية، لا من نص الكتاب
with gzip.open(pg, 'rt', encoding='utf8') as f, open(root + '/pages.jsonl', 'w', encoding='utf8') as g:
    for l in f:
        if not l.strip(): continue
        d = json.loads(l); d['body'] = re.sub(r' {2,}', ' ', MARK.sub('', d.get('body') or '')); g.write(json.dumps(d, ensure_ascii=False) + '\n')
shutil.copy(hf_hub_download(R, PFX + '.meta.json', repo_type='dataset', token=T), root + '/book_metadata.json')
def run(c):
    print('$', ' '.join(c), flush=True); r = subprocess.run(c, capture_output=True, text=True); print((r.stdout + r.stderr)[-600:], flush=True)
    if r.returncode: sys.exit(r.returncode)
os.makedirs('/tmp/o', exist_ok=True)
run([sys.executable, 'tools/corpus/shamela_to_db.py', '/tmp/book', '/tmp/o/s.db'])
run([sys.executable, 'tools/corpus/convert_idx.py', '/tmp/o/s.db', '/tmp/o', 'musnad'])
os.environ['NO_GUILLEMETS'] = '1'
run([sys.executable, 'tools/lm/sft_build.py', '/tmp/o', '/tmp/o/musnad_sft.jsonl', 'musnad', str(N), '/tmp/o/musnad_sft_held.jsonl'])
rows = [json.loads(l) for l in open('/tmp/o/musnad_sft.jsonl', encoding='utf8')]
print('أمثلة:', len(rows), collections.Counter(r['task'] for r in rows), flush=True)
print('عيّنة locate:', next(r for r in rows if r['task'] == 'locate')['text'][-700:], flush=True)
# إحالات الكتاب: «العنوان» (رقم)
tx = ''.join((json.loads(l).get('body') or '') + '\n' for l in open(root + '/pages.jsonl', encoding='utf8'))
cit = re.findall(r'«([^»]{2,45})»\s*\(([٠-٩0-9][٠-٩0-9،\- ]{0,14})\)', tx)
c = collections.Counter(t for t, _ in cit); print('إحالات «عنوان» (رقم):', len(cit), 'مصدرًا مختلفًا:', len(c), c.most_common(12), flush=True)
for f in ('musnad_sft.jsonl', 'musnad_sft_held.jsonl', 'nawa_musnad.cix', 'nawa_musnad.chk', 'nawa_musnad.dir', 'nawa_musnad.lex', 'nawa_musnad.pst'):
    p = '/tmp/o/' + f
    if os.path.exists(p): a.upload_file(path_or_fileobj=p, path_in_repo='musnad/' + f, repo_id=R, repo_type='dataset'); print('رُفع', f, os.path.getsize(p), flush=True)
