# اختبار منطق العدّ والمراجعة في selfdev بلا شبكة ولا متصفح.
import os, sys, json, tempfile
H = os.path.dirname(os.path.abspath(__file__)); fail = []
def chk(c, m):
    if not c: fail.append(m); print('فشل:', m)
d = tempfile.mkdtemp(); os.makedirs(d + '/agent')
rows = [
 {'task': 'G1', 'result': 'رُفض', 'at': '2026-12-16T01:00:00Z'},                      # قبل EPOCH: لا يُحسب
 {'task': 'G1', 'result': 'قُبل ودُفع إلى فرع للمراجعة', 'at': '2026-12-16T02:00:00Z'},
 {'task': 'G2', 'result': 'رُفض', 'at': '2026-12-23T01:00:00Z'},
 {'task': 'G2', 'result': 'رُفض', 'at': '2026-12-23T02:00:00Z'},
 {'task': 'G7', 'result': 'قُبل ودُفع إلى فرع للمراجعة', 'at': '2026-12-23T03:00:00Z'},
 {'task': None, 'result': 'لا مهمة', 'at': '2026-12-23T04:00:00Z'}]
open(d + '/agent/selfdev-log.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n')
sys.argv = ['selfdev.py', d]; sys.path.insert(0, H)
import selfdev as S
chk(S.attempts() == {'G2': 2}, 'العدّ بعد EPOCH بلا المقبول: %s' % S.attempts())
chk(S.pending() == {'G7'}, 'المقبول بعد EPOCH ينتظر المراجعة: %s' % S.pending())
# attempt(): نموذج مزيّف يعيد تعديلًا صالحًا ثم خارج النطاق
os.chdir(d); open('a.js', 'w', encoding='utf-8').write('var x = 1;\nvar y = 2;\n')
task = {'id': 'T', 'title': 't', 'how': 'h', 'evidence': ['e'], 'files': ['a.js']}
S.agent.ask = lambda *a, **k: (json.dumps({'edits': [{'file': 'a.js', 'old': 'var y = 2;', 'new': 'var y = 3;'}]}), '')
ok, why, ed, tc = S.attempt(task, ['ctx'], ''); chk(ok and tc == {'a.js'} and 'var y = 3;' in open('a.js', encoding='utf-8').read(), 'تعديل صالح: ' + why)
S.agent.ask = lambda *a, **k: (json.dumps({'edits': [{'file': 'b.js', 'old': 'x', 'new': 'y'}]}), '')
ok, why, ed, tc = S.attempt(task, ['ctx'], ''); chk(not ok and 'خارج نطاق' in why, 'ملف خارج النطاق: ' + why)
S.agent.ask = lambda *a, **k: (json.dumps({'edits': [{'file': 'a.js', 'old': 'zzz', 'new': 'y'}]}), '')
ok, why, ed, tc = S.attempt(task, ['ctx'], ''); chk(not ok and 'يطابق 0' in why, 'نص غير موجود: ' + why)
got = {}
S.agent.ask = lambda p, *a, **k: (got.update(p=p) or json.dumps({'edits': []}), '')
S.attempt(task, ['ctx'], 'سبب سابق'); chk('سبب سابق' in got['p'], 'التغذية الراجعة تصل إلى النموذج')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
