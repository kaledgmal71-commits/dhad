import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tool_exec as X
assert X.parse_program('حال_الراوي("زر بن حبيش")') == ('حال_الراوي', ['زر بن حبيش'])
assert X.parse_program('معجم("لسان العرب", "علم")') == ('معجم', ['لسان العرب', 'علم'])
for bad in ('حال_الراوي(', 'حذف("x")', 'حال_الراوي("a", "b")', 'حال_الراوي(__import__("os"))', 'حال_الراوي("a") + 1', ''):
    try: X.parse_program(bad); raise SystemExit('قُبل برنامج فاسد: ' + bad)
    except ValueError: pass
T = lambda q, a: '<|سؤال|>\n%s\n<|جواب|>\n%s' % (q, a)
kb = X.KB(); n = kb.load('t', [{'text': T('ما حال الراوي زِرّ بن حُبَيش؟', 'ثقة جليل')}, {'text': T('ما أقوال النقاد في الراوي زر بن حبيش؟', 'وثقه ابن معين')},
    {'text': T('ما حال الراوي محمد بن علي؟', 'ثقة')}, {'text': T('ما حال الراوي محمد بن علي؟', 'ضعيف')}, {'text': T('ما ورد في «لسان العرب» في مادة (علم)؟', 'نصٌّ')},
    {'text': T('خرّج الحديث: «إنما الأعمال بالنيات وإنما لكل امرئ ما نوى فمن كانت هجرته»', 'أخرجه البخاري (1)')}, {'text': 'سطر فاسد'}])
assert n == 6, n
r = X.execute('حال_الراوي("زر بن حبيش")', kb); assert r['status'] == 'found' and r['records'][0]['answer'] == 'ثقة جليل' and r['records'][0]['source'] == ('t', 0)
assert X.execute('أقوال_النقاد("زر بن حبيش")', kb)['records'][0]['answer'] == 'وثقه ابن معين'
r = X.execute('حال_الراوي("محمد بن علي")', kb); assert r['status'] == 'ambiguous' and [x['answer'] for x in r['records']] == ['ثقة', 'ضعيف']
assert X.execute('حال_الراوي("فلان الفلاني")', kb)['status'] == 'not_found'
assert X.execute('معجم("لسان العرب", "علم")', kb)['records'][0]['answer'] == 'نصٌّ'
assert X.execute('تخريج("إنما الأعمال بالنيات وإنما لكل امرئ ما نوى فمن كانت هجرته")', kb)['status'] == 'found'
assert X.execute('حال_الراوي(x)', kb)['status'] == 'error'
kb2 = X.KB(); assert kb2.add_index([{'id': 3320, 'short': 'أبو هريرة', 'aliases': [['ابو', 'هريره'], ['عبد', 'الرحمن', 'بن', 'صخر']], 'rank': 'صحابي', 'tab_name': 'الأولى', 'death_raw': '57 هـ', 'kunya': 'أبو هريرة', 'nasab': None, 'rel': 'روى عنه: أبو صالح السمان'}, {'id': 9, 'short': 'فلان', 'aliases': [['فلان']]}]) == 1
r = X.execute('حال_الراوي("أبي هريرة")', kb2); assert r['status'] == 'found' and 'رتبته عند ابن حجر: صحابي.' in r['records'][0]['answer'] and r['records'][0]['source'] == ('narrator_index', 3320), r
assert X.execute('حال_الراوي("عبد الرحمن بن صخر")', kb2)['status'] == 'found' and X.execute('حال_الراوي("أُبيّ بن كعب")', kb2)['status'] == 'not_found'
assert X.norm('أبي بن كعب') == 'ابي بن كعب' and X.norm('عن أبي هريرة') == 'عن ابو هريره'
print('منفِّذ الأدوات: نجح')
