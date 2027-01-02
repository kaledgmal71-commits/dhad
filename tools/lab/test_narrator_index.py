import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import narrator_index as NI
bio = json.dumps({'summary': [['الكنية', 'أبو هريرة'], ['طبقة رواة التقريب', 'الأولى'], ['تاريخ الوفاة', '57 هـ'], ['علاقات الراوي', 'روى عنه: أبو صالح السمان']]}, ensure_ascii=False)
r = NI.record({'id': 3320, 'short_name': 'أبو هريرة', 'long_name': 'عبد الرحمن بن صخر، وقيل: عبد الرحمن بن غنم', 'biography_text': bio})
assert ['ابو', 'هريره'] in r['aliases'] and ['عبد', 'الرحمن', 'بن', 'صخر'] in r['aliases'] and r['tab'] == 1 and r['death'] == 57 and r['rel'].startswith('روى عنه') and r['rank'] is None, r
r2 = NI.record({'id': 1, 'short_name': 'أُبيّ بن كعب', 'long_name': '', 'biography_text': None}); assert r2['aliases'] and r2['aliases'][0][0] == 'ابي', r2
assert r['tab_name'] == 'الأولى' and r['death_raw'] == '57 هـ'
print('فهرس الرواة: نجح')
