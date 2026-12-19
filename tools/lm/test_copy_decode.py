# اختبار المفكِّك المقيَّد بلا torch: مجزّئ كلمات وهمي ونموذج وهمي «يهلوس» عمدًا؛ الناتج يجب أن يبقى جزءًا حرفيًّا من المقاطع.
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy_decode as C
from sft_data import judge, render
fail = []
def check(c, m):
    if not c: fail.append(m)
S1 = 'قال رسول الله صلى الله عليه وسلم إنما الأعمال بالنيات وإنما لكل امرئ ما نوى فمن كانت هجرته إلى الله ورسوله فهجرته إلى الله ورسوله'
S2 = 'باب الطهارة وهي النظافة والنزاهة عن الأدناس ثم اختلف الفقهاء في حكم الماء الكثير إذا وقعت فيه نجاسة ولم تغيره'
S3 = 'الحمد لله رب العالمين الرحمن الرحيم مالك يوم الدين إياك نعبد وإياك نستعين'
words = sorted(set((S1 + ' ' + S2 + ' ' + S3 + ' كذا وهمي مختلق').split())); V = words + ['»', '—', '<eos>']; ID = {w: i for i, w in enumerate(V)}
EOS = ID['<eos>']; CLOSE = ID['»']; DASH = ID['—']
def decode(ids): return ' '.join(V[i] for i in ids if i < len(words))
def is_end(t): return t in (CLOSE, DASH, EOS)
rnd = random.Random(7)
def mk_topk(script, noise):
    """نموذج وهمي: يفضّل الرمز المكتوب في script لكنه يضع رموزًا مختلقة أولًا بنسبة noise."""
    def topk(ids, k):
        pos = len([x for x in ids if x != -1]); order = list(range(len(V))); rnd.shuffle(order)
        want = script[min(pos - topk.base, len(script) - 1)] if pos - topk.base < len(script) else EOS
        head = [ID[w] if isinstance(w, str) else w for w in [want]]
        junk = [ID['كذا'], ID['وهمي'], ID['مختلق']]
        out = (junk + head) if rnd.random() < noise else (head + junk)
        return (out + order)[:k]
    return topk
sources = [(1, S1), (2, S2), (3, S3)]
# ١) نموذج يهلوس كثيرًا: الناتج جزء حرفي دائمًا
for trial in range(60):
    base = rnd.randint(0, 5); topk = mk_topk([ID[w] for w in S1.split()[3:12]] + [CLOSE], rnd.choice([0.0, 0.3, 0.7, 1.0])); topk.base = 0
    q, n = C.constrained_quote(topk, [], decode, sources, is_end, max_new=20)
    if q is not None:
        check(any(C.valid_end(q, C.ws(s)) for _, s in sources), 'ليس جزءًا حرفيًّا: ' + str(q))
        check(C.valid_end(q, C.ws(dict(sources)[n])), 'الإحالة لا تطابق المقطع')
# ٢) نموذج سليم: ينسخ المقطع المطلوب فعلًا ويقف عند »
topk = mk_topk([ID[w] for w in S2.split()[0:6]] + [CLOSE], 0.0); topk.base = 0
q, n = C.constrained_quote(topk, [], decode, sources, is_end)
check(q == ' '.join(S2.split()[0:6]) and n == 2, 'نسخ سليم ' + str((q, n)))
# ٣) اقتباس مبتور في منتصف كلمة لا يُقبل؛ وإذا بلغ الحد يُقصّ إلى آخر كلمة كاملة
topk = mk_topk([ID[w] for w in S1.split()[0:12]], 0.0); topk.base = 0
q, n = C.constrained_quote(topk, [], decode, sources, is_end, max_new=5)
check(q == ' '.join(S1.split()[0:5]) and n == 1, 'قصّ عند الحد ' + str((q, n)))
# ٤) لا مسار صالح ⇒ لا اقتباس
topk = lambda ids, k: [ID['كذا'], ID['وهمي']]
check(C.constrained_quote(topk, [], decode, sources, is_end) == (None, None), 'لا اقتباس بلا مسار')
# ٥) الامتناع والإحالة يمرّان كما ولّدهما النموذج؛ locate/continue يُعاد توليدهما مقيَّدين
check(C.answer('لم أجد هذا النص في المصادر المعروضة.', 'أين ورد قولهم: «كذا»؟', topk, [], decode, sources, is_end).startswith('لم أجد'), 'الامتناع يبقى')
check(C.answer('في [2].', 'في أي المصادر ورد: «س»؟', topk, [], decode, sources, is_end) == 'في [2].', 'الإحالة تبقى')
topk = mk_topk([ID[w] for w in S3.split()[0:5]] + [CLOSE], 0.5); topk.base = 0
a = C.answer('«هلوسة» — [1]', 'أين ورد قولهم: «الحمد لله رب العالمين»؟', topk, [], decode, sources, is_end, open_ids=())
prompt = render([('أ', S1), ('ب', S2), ('ج', S3)], 'أين ورد قولهم: «الحمد لله رب العالمين»؟') + '\n'
check(a.startswith('«') and a.rstrip().endswith('[3]'), 'صيغة locate ' + a)
# ٦) الحكم الرسمي يعدّ الناتج أمينًا
j = judge('locate', render([('أ', S1), ('ب', S2), ('ج', S3)], 'أين ورد قولهم: «الحمد لله رب العالمين»؟') + 'ا', '«الحمد لله رب العالمين» — [3]', a)
check(j['faithful'] == 1, 'يحكم أمينًا')
check(C.task_of('أكمل النص من المصادر: س') == 'continue' and C.task_of('في أي المصادر ورد: «س»؟') == 'attribute' and C.task_of('كيف حالك') is None, 'تصنيف السؤال')
print('نجح' if not fail else 'فشل: ' + ' | '.join(fail)); sys.exit(1 if fail else 0)
