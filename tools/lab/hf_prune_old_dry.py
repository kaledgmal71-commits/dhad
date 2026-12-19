# تجفيف: يعدّ النسخ القديمة (غير الحالية) في مستودعات الأوزان بلا حذف.
import os; os.environ['REPOS'] = 'kaledgmal/nawa-L3r,kaledgmal/nawa-lm-base-muon,kaledgmal/nawa-lm,kaledgmal/nawa-lm-base,kaledgmal/nawa-L1,kaledgmal/nawa-L2,kaledgmal/nawa-lm-lab'; os.environ['APPLY'] = '0'
exec(open('tools/lab/hf_prune.py', encoding='utf8').read())
