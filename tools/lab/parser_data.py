# بيانات التجربة ١٥: سؤال بالعربية → برنامج استدعاء أداة (تُنفَّذ على جداولنا فتعيد جوابًا حرفيًّا بمرجعه). القوالب مفصولة: مرئية للتدريب وغير مرئية للقياس.
import hashlib, random, re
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
def prog(tool, a): return '%s(%s)' % (tool, ', '.join('"%s"' % x.replace('"', "'") for x in a))
_PRE = ['', '', '', 'لو سمحت ', 'يا نواة ', 'سؤال: ']
def render(tool, tpl, args, rng):
    kw = dict(n=args[0], m=args[0]) if tool != 'معجم' else dict(lx=args[0], r=args[1]); q = _PRE[rng.randrange(len(_PRE))] + tpl.format(**kw)
    return q.strip()
def split_key(s, mod=10): return int(hashlib.md5(s.encode()).hexdigest(), 16) % mod
def make(entities, per_entity=3, seed=3):
    """entities: {tool: [args-tuples]}. يعيد (train, test_seen, test_unseen): قوائم (سؤال، برنامج، أداة). الكيانات المحجوزة بالتجزئة (١٠٪) لا تظهر في التدريب أبدًا."""
    rng = random.Random(seed); tr, ts, tu = [], [], []
    for tool, ents in entities.items():
        for a in ents:
            held = split_key('|'.join(a)) == 0
            if held:
                ts.append((render(tool, rng.choice(T[tool][SEEN]), a, rng), prog(tool, a), tool)); tu.append((render(tool, rng.choice(T[tool][HELD]), a, rng), prog(tool, a), tool))
            else:
                for tpl in rng.sample(T[tool][SEEN], min(per_entity, 9)): tr.append((render(tool, tpl, a, rng), prog(tool, a), tool))
    rng.shuffle(tr); return tr, ts, tu
def regex_parser():
    """الأساس التقليدي: ينسخ قوالب التدريب المرئية فقط إلى تعابير نمطية؛ لا يعمل خارجها."""
    R = []
    for tool, tpls in T.items():
        for t in tpls[SEEN]:
            ph = re.findall(r'\{(\w+)\}', t); pat = '^(?:لو سمحت |يا نواة |سؤال: )?' + re.escape(t)
            for p in ph: pat = pat.replace(re.escape('{' + p + '}'), '(.+?)', 1)
            R.append((tool, re.compile(pat + '$')))
    def parse(q):
        for tool, rx in R:
            m = rx.match(q.strip())
            if m: return prog(tool, [g.strip() for g in m.groups()])
        return None
    return parse
