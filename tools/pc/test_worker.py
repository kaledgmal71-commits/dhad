# اختبار عامل الحاسوب (بلا بطاقة ولا شبكة): تخطيط الذاكرة، قراءة الوظيفة، ثبات مفاتيح job.json، وجود ملف التشغيل وشروطه.
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worker as W
fail = []
def check(c, m):
    if not c: fail.append(m)
H = os.path.dirname(os.path.abspath(__file__))
check(W.plan(24) == (10, 4) and W.plan(16) == (10, 4), 'بطاقة ١٦–٢٤ جيجا: ١٠×٤')
check(W.plan(12) == (6, 7) and W.plan(8) == (4, 10) and W.plan(6) == (2, 20) and W.plan(4) == (1, 40), 'تدرّج الذاكرة')
check(W.plan(3) is None and W.plan(0) is None, 'أقل من ٤ جيجا ترفض')
check(all(mb * acc >= 38 for mb, acc in [W.plan(v) for v in (4, 6, 8, 12, 24)]), 'حجم الدفعة الفعّال قريب من ٤٠')
j = json.load(open(os.path.join(H, 'job.json'), encoding='utf-8'))
for k in ('enabled', 'hf_repo', 'init_repo', 'preset', 'sft', 'muon', 'chunk_hours', 'upload_every_h', 'squash_after_upload'): check(k in j, 'مفتاح ناقص ' + k)
check(j['hf_repo'] != 'kaledgmal/nawa-L3r', 'لا يكتب العامل في مستودع كاجل (يتنازعان الأوزان)')
check(j['hf_repo'].endswith('p') and j['squash_after_upload'], 'الضغط فقط لمستودع هذا الجهاز وحده')
check(j['chunk_hours'] >= 0.5, 'جولة أقصر من نصف ساعة تضيّع وقتها في التحميل')
bat = open(os.path.join(H, 'start-nawa-pc.bat'), encoding='utf-8').read()
for s in ('worker.py', 'token.txt', 'schtasks', ':loop', 'chcp 65001'): check(s in bat, 'ملف التشغيل ينقصه ' + s)
check('hf_' not in bat, 'لا توكن داخل ملف التشغيل')
tr = open(os.path.join(H, '..', 'lm', 'train.py'), encoding='utf-8').read()
check("NO_UPLOAD" in tr and "None if NO_UPLOAD else hf_get('last.pt')" in tr, 'train.py يفقد وضع الجهاز الشخصي')
print('نجح' if not fail else 'فشل: ' + ' | '.join(fail)); sys.exit(1 if fail else 0)
