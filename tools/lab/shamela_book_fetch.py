# ينزّل كتابًا من Shamela4_Full_DB (BOOK_DIR) ويقيسه، ثم يحفظه في مستودع خاص (بيانات تدريب لا تُنشر؛ طبعة محقَّقة حديثة).
# يرفض الرفع إن لم يكن المستودع خاصًّا.
import os, sys, json, gzip, re, collections
from huggingface_hub import hf_hub_download, HfApi
T = os.environ.get('HF_TOKEN'); D = 'AuthenticIlm/Shamela4_Full_DB'
BD = os.environ.get('BOOK_DIR', '06__كتب-السنة/5251__المسند-المصنف-المعلل'); DST = os.environ.get('DST', 'kaledgmal/nawa-books-private')
OUT = os.environ.get('OUT_NAME', 'shamela4/musnad_musannaf_mualal_5251')
a = HfApi(token=T)
fs = {n: hf_hub_download(D, BD + '/' + n, repo_type='dataset', token=T) for n in ('book_metadata.json', 'pages.jsonl', 'toc.jsonl')}
m = json.load(open(fs['book_metadata.json'], encoding='utf8')); print('وصف:', json.dumps({k: str(v)[:80] for k, v in m.items()}, ensure_ascii=False)[:700], flush=True)
pages = [json.loads(l) for l in open(fs['pages.jsonl'], encoding='utf8') if l.strip()]
chars = sum(len(p.get('body') or '') for p in pages); parts = collections.Counter(p.get('part') for p in pages)
print('صفحات:', len(pages), '| حروف:', chars, '| أجزاء:', len(parts), '| مفاتيح الصفحة:', sorted(pages[0].keys()), flush=True)
dia = sum(len(re.findall('[\u064B-\u0652]', p.get('body') or '')) for p in pages); base = sum(len(re.findall('[\u0621-\u064A]', p.get('body') or '')) for p in pages)
print('نسبة التشكيل إلى الحروف: %.3f' % (dia / max(base, 1)), flush=True)
toc = [json.loads(l) for l in open(fs['toc.jsonl'], encoding='utf8') if l.strip()]; print('عناوين الفهرس:', len(toc), toc[:3], flush=True)
mid = pages[len(pages) // 2]; print('عيّنة صفحة', mid.get('part'), mid.get('page_num'), ':', (mid.get('body') or '')[:500].replace('\n', ' '), flush=True)
nums = re.findall(r'(?m)^\s*(\d{1,6})\s*[-–ـ]\s', ''.join((p.get('body') or '') + '\n' for p in pages[:400])); print('أسطر مرقَّمة بنمط «رقم -» في أول ٤٠٠ صفحة:', len(nums), flush=True)
info = a.dataset_info(DST)
if not info.private: print('المستودع', DST, 'عام؛ لا رفع'); sys.exit(3)
tmp = '/tmp/book.jsonl.gz'
with gzip.open(tmp, 'wt', encoding='utf8') as f:
    for p in pages: f.write(json.dumps(p, ensure_ascii=False) + '\n')
a.upload_file(path_or_fileobj=tmp, path_in_repo=OUT + '.pages.jsonl.gz', repo_id=DST, repo_type='dataset')
a.upload_file(path_or_fileobj=fs['toc.jsonl'], path_in_repo=OUT + '.toc.jsonl', repo_id=DST, repo_type='dataset')
a.upload_file(path_or_fileobj=fs['book_metadata.json'], path_in_repo=OUT + '.meta.json', repo_id=DST, repo_type='dataset')
print('رُفع إلى', DST, OUT, os.path.getsize(tmp), 'بايت مضغوطة', flush=True)
