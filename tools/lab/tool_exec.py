# منفِّذ الأدوات: يأخذ برنامجًا نصيًّا ينتجه المحلِّل (مثل: حال_الراوي("زر بن حبيش")) وينفِّذه حتميًّا على جداول المعرفة، فيعيد الجواب المخزَّن حرفيًّا مع مرجعه.
# لا توليد هنا إطلاقًا: إن لم يوجد سجلّ يعيد «غير موجود» ولا يختلق. القواعد: نحوٌ صارم للبرنامج (لا eval)، تطبيع للمطابقة فقط، والالتباس يُعرَض كاملًا لا يُرجَّح بصمت.
import re, collections
_G = re.compile(r'^\s*([^\s(),"]+)\s*\(\s*((?:"[^"]*"\s*(?:,\s*"[^"]*"\s*)*)?)\)\s*$')
_A = re.compile(r'"([^"]*)"')
_TASH = re.compile('[\u064B-\u0652\u0670\u0640]')
def norm(s):
    s = _TASH.sub('', s or ''); s = re.sub('[إأآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', s).strip()
ARITY = {'حال_الراوي': 1, 'أقوال_النقاد': 1, 'تخريج': 1, 'معجم': 2}
def parse_program(s):
    """(أداة، [وسائط]) أو يرفع ValueError. لا يقبل إلا أداةً معروفة بعدد وسائطها."""
    m = _G.match(s or '')
    if not m: raise ValueError('صياغة البرنامج غير صالحة')
    tool, args = m.group(1), _A.findall(m.group(2))
    if tool not in ARITY: raise ValueError('أداة غير معروفة: ' + tool)
    if len(args) != ARITY[tool]: raise ValueError('عدد وسائط %s يجب أن يكون %d' % (tool, ARITY[tool]))
    return tool, args
_QA = re.compile(r'<\|سؤال\|>\n(.*?)\n<\|جواب\|>\n(.*)$', re.S)
_PAT = (('حال_الراوي', re.compile(r'^ما حال الراوي (.+?)؟$')), ('أقوال_النقاد', re.compile(r'^ما أقوال النقاد في الراوي (.+?)؟$')),
        ('تخريج', re.compile(r'^خرّج الحديث:.*?«([^»]+)»', re.S)), ('معجم', re.compile(r'^ما ورد في «(.+?)» في مادة \((.+?)\)؟$')))
class KB:
    """جداول المعرفة: tool → {مفتاح مطبَّع: [سجلّات]}. السجلّ = {key, answer, source}. source = (اسم المصدر، رقم السطر)."""
    def __init__(self): self.t = {k: collections.defaultdict(list) for k in ARITY}
    def add_text(self, text, source):
        m = _QA.match(text.strip())
        if not m: return False
        q, a = m.group(1).strip(), m.group(2).strip()
        for tool, rx in _PAT:
            g = rx.match(q)
            if g:
                key = tuple(norm(x) for x in g.groups()) if tool == 'معجم' else norm(g.group(1))
                if tool == 'تخريج': key = norm(' '.join(g.group(1).split()[:14]))
                self.t[tool][key].append({'key': g.groups(), 'answer': a, 'source': source}); return True
        return False
    def load(self, name, rows):
        n = 0
        for i, r in enumerate(rows): n += self.add_text(r.get('text', ''), (name, i))
        return n
def execute(program, kb):
    """يعيد dict: status ∈ found/ambiguous/not_found/error، وlist بالسجلّات (الجواب حرفيًّا والمصدر)."""
    try: tool, args = parse_program(program)
    except ValueError as e: return {'status': 'error', 'error': str(e), 'records': []}
    key = tuple(norm(a) for a in args) if tool == 'معجم' else norm(args[0])
    if tool == 'تخريج': key = norm(' '.join(args[0].split()[:14]))
    rec = kb.t[tool].get(key, [])
    return {'status': 'found' if len(rec) == 1 else ('ambiguous' if rec else 'not_found'), 'tool': tool, 'args': args, 'records': rec}
