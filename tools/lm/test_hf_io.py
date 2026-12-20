import io, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hf_io import Uploader, EXIT_UPLOAD
fail = []
def check(c, m):
    if not c: fail.append(m); print('✗', m)
class Api:
    def __init__(s, bad=()): s.bad = set(bad); s.calls = []
    def upload_file(s, path_or_fileobj, path_in_repo, repo_id):
        s.calls.append(path_in_repo)
        if path_in_repo in s.bad or ('*' in s.bad): raise RuntimeError('Private storage limit reached for user x')
class Exit(Exception): pass
def ex(code): raise Exit(code)
tmp = tempfile.NamedTemporaryFile(delete=False); tmp.write(b'x'); tmp.close()
# سليم
u = Uploader(Api(), 'r', exit_fn=ex); check(u.preflight() and u.put(tmp.name, 'last.pt') and u.put(tmp.name, 'status.json'), 'مسار سليم')
u.finish()
# فحص مسبق يفشل حين تمتلئ الحصة
check(not Uploader(Api(['*']), 'r', exit_fn=ex).preflight(), 'الفحص المسبق يكشف امتلاء الحصة')
# فشل ملف غير حرج لا يوقف
u = Uploader(Api(['status.json']), 'r', exit_fn=ex); check(u.put(tmp.name, 'status.json') is False and not u.critical_failed, 'فشل status.json لا يوقف')
# فشل واحد لملف حرج ثم نجاح: لا إيقاف ولا فشل نهائي
a = Api(['last.pt']); u = Uploader(a, 'r', exit_fn=ex); u.put(tmp.name, 'last.pt'); a.bad.clear(); u.put(tmp.name, 'last.pt'); u.finish(); check(True, 'تعافٍ بعد فشل واحد')
# فشلان متتاليان لملف حرج: إيقاف برمز ٦
u = Uploader(Api(['last.pt']), 'r', exit_fn=ex); u.put(tmp.name, 'last.pt')
try: u.put(tmp.name, 'last.pt'); check(False, 'كان يجب الإيقاف')
except Exit as e: check(e.args[0] == EXIT_UPLOAD, 'الإيقاف برمز ٦')
# فشل أخير عند النهاية: التشغيل فاشل
u = Uploader(Api(['nawa_lm.npz']), 'r', max_consecutive=5, exit_fn=ex); u.put(tmp.name, 'nawa_lm.npz')
try: u.finish(); check(False, 'كان يجب فشل النهاية')
except Exit as e: check(e.args[0] == EXIT_UPLOAD, 'النهاية بلا رفع حرج تفشل')
# بلا api (محلي): كل شيء ينجح
check(Uploader(None, 'r').preflight() and Uploader(None, 'r').put(tmp.name, 'last.pt'), 'بلا HF يعمل محليًّا')
# التقليم التلقائي بعد الرفع الحرج: يحذف القديم ويبقي الحالي والهامش وشاهات المستودعات الأخرى؛ فشله لا يوقف التدريب
class O:
    def __init__(s, **k): s.__dict__.update(k)
class PApi(Api):
    def __init__(s, boom=False): super().__init__(); s.boom = boom; s.deleted = []
    def list_models(s, author=None): return [O(id='u/me'), O(id='u/other')]
    def repo_info(s, rid, repo_type=None, files_metadata=False):
        if rid == 'u/other': return O(siblings=[O(rfilename='last.pt', lfs=O(sha256='OTHERCUR'))])
        return O(siblings=[O(rfilename='last.pt', lfs=O(sha256='CUR')), O(rfilename='status.json', lfs=None)])
    def list_lfs_files(s, rid, repo_type=None):
        if s.boom: raise RuntimeError('boom')
        L = [('CUR', 'last.pt', '10'), ('o1', 'last.pt', '09'), ('o2', 'last.pt', '08'), ('o3', 'last.pt', '07'), ('OTHERCUR', 'last.pt', '06'), ('pf', '.preflight', '05')]
        return [O(file_oid=a, filename=b, pushed_at=c, size=10 ** 9) for a, b, c in L if a not in s.deleted]
    def permanently_delete_lfs_files(s, rid, files, rewrite_history=True, repo_type=None): s.deleted += [f.file_oid for f in files]
pa = PApi(); u = Uploader(pa, 'u/me', exit_fn=ex); u.prune_every = 0; u.put(tmp.name, 'last.pt')
check(sorted(pa.deleted) == ['o2', 'o3', 'pf'], 'التقليم يحذف القديم فقط ويُبقي الحالي وأحدث نسخة قديمة وشاه المستودع الآخر (%s)' % pa.deleted)
pb = PApi(boom=True); u = Uploader(pb, 'u/me', exit_fn=ex); u.prune_every = 0; check(u.put(tmp.name, 'last.pt') is True and not u.critical_failed, 'فشل التقليم لا يُفشل الرفع ولا التدريب')
pc = PApi(); u = Uploader(pc, 'u/me', exit_fn=ex); u.put(tmp.name, 'status.json'); check(pc.deleted == [], 'ملف غير حرج لا يُطلق التقليم')
pd = PApi(); u = Uploader(pd, 'u/me', exit_fn=ex); u.put(tmp.name, 'last.pt'); u.put(tmp.name, 'last.pt'); check(len(pd.deleted) == 3, 'الخنق: تقليم واحد خلال الفاصل')
# حارس ثابت: المجزّئ المنزَّل من INIT_REPO يُرفع إلى مستودع المستوى (غيابه أفشل تقييم L3 مرتين)
if 'if not EVAL_ONLY: hf_put(tp)' not in open(__file__.replace('test_hf_io.py', 'train.py'), encoding='utf-8').read(): fail.append('مجزّئ المستوى')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)

