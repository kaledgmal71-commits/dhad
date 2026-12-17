# رفع الأوزان إلى Hugging Face مع كشف الفشل: كان الرفع يطبع «تعذّر الرفع» ويكمل فيُعدّ التشغيل ناجحًا وتضيع ساعات التدريب
# (حصة التخزين الخاصة امتلأت فرُفضت كل نقاط الحفظ). الآن: فحص مسبق قبل التدريب، وإيقاف بعد فشلين متتاليين لملف حرج، وفشل صريح عند النهاية.
import io, os, sys
CRITICAL = ('last.pt', 'nawa_lm.npz')   # فقدانهما يعني ضياع التدريب
EXIT_UPLOAD = 6


class Uploader:
    def __init__(self, api, repo, max_consecutive=2, exit_fn=sys.exit):
        self.api, self.repo, self.max_consecutive, self.exit_fn = api, repo, max_consecutive, exit_fn
        self.consecutive = 0; self.critical_failed = False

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
            if n in CRITICAL: self.consecutive = 0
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
