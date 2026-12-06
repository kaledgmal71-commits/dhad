# اختبار قناع الضبط: لا خسارة على السياق، والجواب وعلامة النهاية فقط يُتوقَّعان؛ والطويل يُسقَط.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sft_data import mask_example, split_text, render, ABSTAIN
ok = 0; bad = 0
def t(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', m)
x, y = mask_example([10, 11, 12], [20, 21], 1, 16)
t(x == [10, 11, 12, 20, 21], 'x')
t(y == [-100, -100, 20, 21, 1], 'y: أول هدف هو أول رمز في الجواب، ثم الجواب، ثم النهاية: %s' % y)
t(len(x) == len(y), 'الطول')
t(mask_example([1] * 10, [2] * 7, 1, 16) is None, 'الأطول من T+1 يُسقَط')
t(mask_example([1] * 10, [2] * 6, 1, 16) is not None, 'حدّ T+1 مقبول')
t(mask_example([], [2], 1, 8) is None and mask_example([3], [], 1, 8) is None, 'فارغ مرفوض')
# مثال حقيقي بصيغة الضبط: القسمة ثم القناع يطابقان
txt = render([('عنوان', 'نص أول طويل')], 'أين ورد قولهم: «نص أول»؟') + ABSTAIN
pr, an = split_text(txt)
t(pr.endswith('<|جواب|>\n') and an == ABSTAIN, 'قسمة السياق والجواب')
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
