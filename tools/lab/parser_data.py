# بيانات التجربة ١٥: سؤال بالعربية → برنامج استدعاء أداة (تُنفَّذ على جداولنا فتعيد جوابًا حرفيًّا بمرجعه). القوالب مفصولة: مرئية للتدريب وغير مرئية للقياس.
import hashlib, json, os, random, re
SEEN, HELD = slice(0, 9), slice(9, 12)
T = {
 'حال_الراوي': ['ما حال الراوي {n}؟', 'ما رتبة {n} عند ابن حجر؟', 'هل {n} ثقة؟', 'إيه حال الراوي {n}؟', 'ما طبقة {n} في التقريب؟', 'عرّفني بحال {n}', 'أريد معرفة حال الراوي {n}', '{n} ما درجته؟', 'ما الحكم على الراوي {n}؟',
                'قل لي عن الراوي {n}: ثقة أم ضعيف؟', 'حال {n} إيه؟', 'بخصوص {n}، كيف يُعدّ عند أهل الحديث؟'],
 'أقوال_النقاد': ['ما أقوال النقاد في الراوي {n}؟', 'ماذا قال العلماء عن {n}؟', 'هات كلام أهل الجرح والتعديل في {n}', 'إيه اللي اتقال عن {n}؟', 'أقوال الأئمة في {n}', 'من وثّق {n} ومن ضعّفه؟', 'اذكر الجرح والتعديل في {n}', 'ما قيل في {n}؟',
                'كلام النقاد على {n}', 'ما رأي أئمة الحديث في الراوي {n}؟', 'هل تكلّم أحد في {n}؟', 'اللي قالوه في {n} إيه؟'],
 'تخريج': ['خرّج الحديث: {m}', 'خرّج لي هذا الحديث: «{m}»', 'أين أجد هذا الحديث؟ {m}', 'من أخرج: {m}؟', 'أريد تخريج: {m}', 'تخريج حديث «{m}»', 'ما مصادر الحديث: {m}؟', 'دلّني على مخرّجي هذا الحديث: {m}', 'خرج الحديث ده: {m}',
          'هل ورد في الكتب: {m}', 'اذكر طرق الحديث التالي: {m}', 'حديث «{m}» أين رُوي؟'],
 'معجم': ['ما ورد في «{lx}» في مادة ({r})؟', 'ماذا يقول {lx} في مادة {r}؟', 'هات مادة {r} من {lx}', 'شرح {r} في {lx}', 'معنى {r} في {lx}', 'افتح لي مادة ({r}) في «{lx}»', 'ما تفسير جذر {r} عند {lx}؟', 'أريد مادة {r} من معجم {lx}',
         'ابحث في {lx} عن {r}', 'إيه معنى {r} في {lx}؟', '{lx}: مادة {r} تقول إيه؟', 'نص مادة {r} عند {lx}'],
}
# صياغات تدريب إضافية (عامية ومختصرة) لا تدخل الاختبار أبدًا؛ تُفعَّل بـextra=True وتُعطى للمحلل النمطي أيضًا إنصافًا.
EXTRA = {
 'حال_الراوي': ['عايز أعرف درجة الراوي {n}', 'قولي {n} مقبول ولا مجروح', 'الراوي {n} — الحكم عليه', 'درجة {n}', 'تقريب التهذيب: {n}', 'ما مرتبة {n} في الجرح والتعديل؟', 'ياريت تفيدني عن الراوي {n}', 'الراوي: {n}'],
 'أقوال_النقاد': ['عايز كلام الأئمة عن {n}', 'انقل لي أقوال علماء الرجال في {n}', 'جرح {n} وتعديله', '{n} — أقوال النقاد', 'تراجم الرجال: {n}', 'هات الجرح والتعديل للراوي {n}', 'أريد ما نُقل عن الأئمة في {n}', 'أقوال النقاد: {n}'],
 'تخريج': ['عايز تخريج الحديث ده: {m}', 'خرجلي: {m}', 'تخريج: {m}', 'الحديث {m} — مصادره', 'في أي كتاب ورد: {m}', 'من رواه: {m}', 'أريد معرفة من أخرج هذا الحديث {m}', 'ابحث عن تخريج «{m}»'],
 'معجم': ['عايز مادة {r} من {lx}', '{lx} — {r}', 'مادة {r}: {lx}', 'اعرض مادة {r} في معجم {lx}', 'قولي {lx} قال إيه في {r}', 'ماذا ذكر {lx} عن مادة {r}؟', 'ورد في {lx} مادة ({r})', 'المعجم {lx} والجذر {r}'],
}
# صياغات مولَّدة بنموذج خارجي (tools/lab/gen_phrasings.js) ومصفّاة بقرائن لفظية: أساليب التدريب تدخل التدريب، وأسلوبان كاملان (gulf وwh) محجوزان للاختبار فقط. تسميتها ضوضائية بعض الشيء، فنتيجتها ثانوية قياسًا بالقوالب اليدوية المحجوزة.
GEN_TRAIN, GEN_TEST = {t: [] for t in T}, {t: [] for t in T}
_GP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'phrasings_clean.json')
if os.path.exists(_GP):
    for _t, _d in json.load(open(_GP, encoding='utf-8')).items():
        for _s, _v in _d.items(): (GEN_TEST if _s in ('gulf', 'wh') else GEN_TRAIN)[_t].extend(_v)
def prog(tool, a): return '%s(%s)' % (tool, ', '.join('"%s"' % x.replace('"', "'") for x in a))
_PRE = ['', '', '', 'لو سمحت ', 'يا نواة ', 'سؤال: ']
def render(tool, tpl, args, rng):
    kw = dict(n=args[0], m=args[0]) if tool != 'معجم' else dict(lx=args[0], r=args[1]); q = _PRE[rng.randrange(len(_PRE))] + tpl.format(**kw)
    return q.strip()
def _pool(tool, extra, gen): return T[tool][SEEN] + (EXTRA[tool] if extra else []) + (GEN_TRAIN[tool] if gen else [])
def split_key(s, mod=10): return int(hashlib.md5(s.encode()).hexdigest(), 16) % mod
def make(entities, per_entity=3, seed=3, extra=False, gen=False, with_gen_test=False):
    """entities: {tool: [args-tuples]}. يعيد (train, test_seen, test_unseen): قوائم (سؤال، برنامج، أداة). الكيانات المحجوزة بالتجزئة (١٠٪) لا تظهر في التدريب أبدًا."""
    rng = random.Random(seed); tr, ts, tu, tg = [], [], [], []
    for tool, ents in entities.items():
        for a in ents:
            held = split_key('|'.join(a)) == 0
            if held:
                ts.append((render(tool, rng.choice(T[tool][SEEN]), a, rng), prog(tool, a), tool)); tu.append((render(tool, rng.choice(T[tool][HELD]), a, rng), prog(tool, a), tool))
                if GEN_TEST[tool]: tg.append((render(tool, rng.choice(GEN_TEST[tool]), a, rng), prog(tool, a), tool))
            else:
                for tpl in rng.sample(_pool(tool, extra, gen), min(per_entity, len(_pool(tool, extra, gen)))): tr.append((render(tool, tpl, a, rng), prog(tool, a), tool))
    rng.shuffle(tr); return (tr, ts, tu, tg) if with_gen_test else (tr, ts, tu)
def regex_parser(extra=False, gen=False):
    """الأساس التقليدي: ينسخ قوالب التدريب المرئية فقط إلى تعابير نمطية بمجموعات مسمّاة (فلا يتأثر بترتيب الوسائط في القالب)؛ لا يعمل خارجها."""
    R = []
    for tool, tpls in T.items():
        for t in _pool(tool, extra, gen):
            pat = '^(?:لو سمحت |يا نواة |سؤال: )?' + re.escape(t)
            for p in re.findall(r'\{(\w+)\}', t): pat = pat.replace(re.escape('{' + p + '}'), '(?P<%s>.+?)' % p, 1)
            R.append((tool, re.compile(pat + '$')))
    def parse(q):
        for tool, rx in R:
            m = rx.match(q.strip())
            if m:
                g = m.groupdict(); a = [g['lx'], g['r']] if tool == 'معجم' else [g.get('n') or g.get('m')]
                return prog(tool, [x.strip() for x in a])
        return None
    return parse
