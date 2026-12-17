# تغليف: يحذف إصدارات LFS القديمة من مستودع nawa-L3 التالف فقط (أوزانه NaN وسجلّ نسخه ٤٨ نقطة حفظ بلا قيمة). APPLY=0
import os; os.environ['REPOS'] = 'kaledgmal/nawa-L3'; os.environ['APPLY'] = '0'
exec(open('tools/lab/hf_prune.py', encoding='utf8').read())
