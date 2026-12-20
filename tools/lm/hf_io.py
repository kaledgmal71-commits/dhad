# رفع الأوزان إلى Hugging Face مع كشف الفشل: كان الرفع يطبع «تعذّر الرفع» ويكمل فيُعدّ التشغيل ناجحًا وتضيع ساعات التدريب
# (حصة التخزين الخاصة امتلأت فرُفضت كل نقاط الحفظ). الآن: فحص مسبق قبل التدريب، وإيقاف بعد فشلين متتاليين لملف حرج، وفشل صريح عند النهاية.
import io, os, sys, time
CRITICAL = ('last.pt', 'nawa_lm.npz')   # فقدانهما يعني ضياع التدريب
EXIT_UPLOAD = 6


class Uploader:
    def __init__(self, api, repo, max_consecutive=2, exit_fn=sys.exit):
        self.api, self.repo, self.max_consecutive, self.exit_fn = api, repo, max_consecutive, exit_fn
        self.consecutive = 0; self.critical_failed = False
        self.prune_every = 600; self._last_prune = 0; self._others = None   # تقليم النسخ القديمة بعد الرفع الناجح (الحصة تُحسب على كل الإصدارات لا الحالي فقط)

    def preflight(self):
        """يرفع ملفًّا فريدًا ≈١٠٫٥ MB (فوق عتبة LFS) فيظهر امتلاء الحصة قبل أي ساعة تدريب. يعيد False عند الفشل."""
        if not self.api: return True
        try:
            self.api.upload_file(path_or_fileobj=io.BytesIO(os.urandom(10_500_000)), path_in_repo='.preflight', repo_id=self.repo)
            print('فحص الرفع المسبق نجح', self.repo, flush=True); return True
        except Exception as e:
            print('فشل فحص الرفع المسبق:', self.repo, str(e)[:400], flush=True); return False

    def put(self, path, name=None):
        if not self.api: return True
        n = name or os.path.basename(path)
        try:
            self.api.upload_file(path_or_fileobj=path, path_in_repo=n, repo_id=self.repo); print('رُفع', n, flush=True)
            if n in CRITICAL: self.consecutive = 0; self.prune_old()
            return True
        except Exception as e:
            print('تعذّر الرفع', n, str(e)[:400], flush=True)
            if n in CRITICAL:
                self.critical_failed = True; self.consecutive += 1
                if self.consecutive >= self.max_consecutive:
                    print('تكرر فشل رفع ملف حرج؛ يُوقف التدريب بدل هدر ساعات لا يُحفظ ناتجها', flush=True); self.exit_fn(EXIT_UPLOAD)
            return False

    def finish(self):
        """عند نهاية التشغيل: أي ملف حرج لم يُرفع يجعل التشغيل فاشلًا لا ناجحًا."""
        if self.critical_failed and self.consecutive > 0:
            print('نهاية التشغيل بلا رفع ناجح لآخر ملف حرج؛ التشغيل فاشل', flush=True); self.exit_fn(EXIT_UPLOAD)

    def _others_current(self):
        """شاهات الملفات الحالية في كل مستودعات الحساب الأخرى (لا يُحذف إصدار يطابقها). يفشل بالاستثناء فلا تقليم."""
        if self._others is None:
            owner = self.repo.split('/')[0]; shas = set()
            for it in self.api.list_models(author=owner):
                if it.id == self.repo: continue
                for s in self.api.repo_info(it.id, repo_type='model', files_metadata=True).siblings:
                    if getattr(s, 'lfs', None): shas.add(s.lfs.sha256)
            self._others = shas
        return self._others

    def prune_old(self, force=False):
        """يحذف الإصدارات القديمة من مستودع الأوزان ويُبقي الحالي وأحدث نسخة قديمة لكل ملف حرج هامشَ أمان. غير حرج: أي خطأ يُسجَّل ولا يُفشل التدريب."""
        if not self.api or self.critical_failed or (not force and time.time() - self._last_prune < self.prune_every): return 0
        try:
            others = self._others_current()
            cur = {s.lfs.sha256 for s in self.api.repo_info(self.repo, repo_type='model', files_metadata=True).siblings if getattr(s, 'lfs', None)}
            old = [f for f in self.api.list_lfs_files(self.repo, repo_type='model') if f.file_oid not in cur and f.file_oid not in others]
            keep = set()
            for name in CRITICAL:
                v = sorted([f for f in old if f.filename == name], key=lambda f: str(f.pushed_at), reverse=True)
                if v: keep.add(v[0].file_oid)
            dele = [f for f in old if f.file_oid not in keep]
            self._last_prune = time.time()
            if dele:
                self.api.permanently_delete_lfs_files(self.repo, dele, rewrite_history=True, repo_type='model')
                print('قُلّمت %d نسخة قديمة = %.2f GB من %s' % (len(dele), sum(f.size for f in dele) / 1e9, self.repo), flush=True)
            return sum(f.size for f in dele)
        except Exception as e:
            print('تعذّر تقليم النسخ القديمة (غير حرج):', repr(e)[:200], flush=True); self._last_prune = time.time(); return 0
