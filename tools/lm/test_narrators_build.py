import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
import narrators_build as N
fail = 0
def ok(c, m):
    global fail
    print(('نجح ' if c else 'فشل ') + m); fail += (not c)
bio = json.dumps({'summary': [['الرتبة عند ابن حجر', 'ثقة عابد'], ['طبقة رواة التقريب', 'التاسعة'], ['تاريخ الوفاة', '220 هـ']]}, ensure_ascii=False)
cr = json.dumps({'garh': [['أبو حاتم الرازي', [['وقال أبو حاتم: ثقة مأمون متعبد من خيار عباد الله', 'تهذيب التهذيب (1/ 101)', 1], ['قال أبو حاتم: ثقة', 'الكاشف (2/ 86)', 2]]],
                          ['أبو داود', [['قال أبو داود: ثقة صدوق عندي', 'تهذيب الكمال (2/ 301)', 3]]],
                          ['س', [['وقال «كذا»: ثقة جدا هو', 'ك (1)', 4]]]]}, ensure_ascii=False)
r1 = dict(id=3, long_name='\u200cآدم بن أبي إياس: عبد الرحمن', biography_text=bio, criticism_text=cr)
r2 = dict(id=4, long_name='محمد بن عبد الله', biography_text=bio, criticism_text=cr)
r3 = dict(id=5, long_name='محمد بن عبد الله', biography_text=bio, criticism_text=cr)
r4 = dict(id=6, long_name='راو بلا رتبة', biography_text='{"summary": []}', criticism_text=None)
got = list(N.rows([r1, r2, r3, r4]))
ok(len(got) == 2, 'سجل واحد غير مكرر الاسم ينتج مثالين فقط (%d)' % len(got))
t = {r['task']: r['text'] for _, r in got}
ok('رتبته عند ابن حجر: ثقة عابد.' in t['rawi_hukm'] and 'وفاته: 220 هـ.' in t['rawi_hukm'], 'حكم الراوي حرفي من الرتبة والوفاة')
ok('- قال أبو حاتم: ثقة «الكاشف (2/ 86)»' in t['rawi_jarh'], 'يختار أقصر قول لكل ناقد مع مصدره حرفيًا')
ok('«كذا»' not in t['rawi_jarh'], 'يُسقط النص الذي فيه علامات اقتباس')
ok('\u200c' not in t['rawi_hukm'].split('\n')[1], 'يزيل علامات الاتجاه من الاسم')
ok(t['rawi_jarh'].split('\n')[-1].startswith('- ') and t['rawi_jarh'].count('- ') == 2, 'أقوال ناقدين اثنين فقط')
print('نجح' if not fail else 'فشل', 'اختبار narrators_build'); sys.exit(1 if fail else 0)
