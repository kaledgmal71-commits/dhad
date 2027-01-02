import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import program_sft as S, tool_exec as X
E2 = {'حال_الراوي': [('راو%d' % i,) for i in range(120)], 'أقوال_النقاد': [('راو%d' % i,) for i in range(120)], 'تخريج': [('متن %d كذا وكذا هنا الآن معنا' % i,) for i in range(120)], 'معجم': [('لسان العرب', 'ع%d' % i) for i in range(120)]}
tr, held = S.build(E2, cap=500)
assert 0 < len(tr) <= 500 and len(held) > 0 and {h['split'] for h in held} == {'مرئية', 'محجوبة', 'أسلوب_محجوز'}, (len(tr), len(held))
ent = lambda t: t.split('\n')[-1]   # البرنامج
tr_prog = {ent(x['text']) for x in tr}; assert not (tr_prog & {ent(h['text']) for h in held}), 'تسرّب كيان محجوز إلى التدريب'
assert all(x['text'].startswith('<|سؤال|>\n') and '\n<|جواب|>\n' in x['text'] for x in tr + held)
assert all(X.parse_program(ent(x['text'])) for x in tr[:50])
print('بيانات برنامج SFT: نجحت', len(tr), len(held))
