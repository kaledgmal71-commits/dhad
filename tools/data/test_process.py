import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import process as P
fail = []
def check(c, m):
    if not c: fail.append(m); print('✗', m)
AR = 'بسم الله الرحمن الرحيم قال العلماء في هذه المسألة أقوالا كثيرة وذكروا أدلتها '
doc = (AR * 6).strip()
check(P.normalize('كــتاب‏   \u0000 http://x.com/a  جميل') == 'كتاب جميل', 'تطبيع: تطويل وصفري وتحكم ورابط')
check('َ' in P.normalize('الحَمدُ'), 'التشكيل يبقى')
check(P.quality(doc)[1] == '' and P.quality(doc)[0] > 0.9, 'جودة سليمة')
check(P.quality('abc ' * 100)[1] == 'غير عربي', 'غير عربي')
check(P.quality('قصير')[1] == 'قصير', 'قصير')
check(P.quality(('سطر مكرر هنا ' * 15 + '\n') * 10)[1] == 'تكرار أسطر', 'تكرار أسطر')
d = P.Dedup(); out, st = P.process([doc, doc, doc + ' تتمة مختلفة كليا للنص'], d)
check(st['out'] == 2 and st['rej'].get('مكرر') == 1 and st['exact_dup'] == 1, 'تكرار تام داخل التشغيل')
# تكرار تام عبر التشغيلات: بصمات الأول تُمرَّر للثاني
d2 = P.Dedup(d.seen); out2, st2 = P.process([doc], d2); check(st2['out'] == 0, 'تكرار عبر التشغيلات')
# تكرار شبه تام: نص طويل يختلف بكلمة واحدة
import random; random.seed(1); words = [''.join(random.choice('ابتثجحخدذرزسشصضطظعغفقكلمنهوي') for _ in range(random.randint(3, 7))) for _ in range(400)]
big = ' '.join(words); big2 = big.replace(words[200], 'كلمةمختلفة', 1)
d3 = P.Dedup(); out3, st3 = P.process([big, big2], d3); check(st3['out'] == 1 and st3['near_dup'] == 1, 'شبه تكرار: %s' % st3)
check(len(set(P.doc_hash(x) for x in [doc, doc + ' ']))==1, 'البصمة تتجاهل الفراغ')
# بوابة التخصص داخل process: خارج التخصص يُرفض عند gated ويمرّ عند domain
import process as _P
_sport = 'فاز الفريق بالمباراة أمس بهدفين مقابل هدف واحد في الشوط الثاني بعد أداء رائع من اللاعبين وحضور جماهيري كبير في الاستاد وتأهل الفريق إلى الدور القادم من البطولة وسط فرحة المشجعين ' * 4
_o, _s = _P.process([_sport], _P.Dedup(), serve='gated'); check(_s['rej'].get('خارج التخصص') == 1 and not _o, 'gated يرفض الرياضة: %s' % _s)
_o, _s = _P.process([_sport + ' '], _P.Dedup(), serve='domain'); check(_s['out'] == 1, 'domain يقبلها: %s' % _s)
_o, _s = _P.process([_sport + '  '], _P.Dedup()); check(_s['out'] == 1, 'بلا serve: السلوك القديم %s' % _s)   # بلا serve: السلوك القديم
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
