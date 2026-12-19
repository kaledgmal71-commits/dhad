# تنفيذ: يحذف نسخ LFS القديمة (غير الحالية) من مستودعات الأوزان بعد موافقة صريحة. الملفات الحالية لا تُمَسّ.
import os; os.environ['REPOS'] = 'kaledgmal/nawa-L3r,kaledgmal/nawa-lm-base-muon,kaledgmal/nawa-lm,kaledgmal/nawa-lm-base,kaledgmal/nawa-L1,kaledgmal/nawa-L2,kaledgmal/nawa-lm-lab'; os.environ['APPLY'] = '1'
exec(open('tools/lab/hf_prune.py', encoding='utf8').read())
