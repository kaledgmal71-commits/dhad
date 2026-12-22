# بوابة التخصص لمحطة البيانات: دوال صرفة بلا شبكة (تُختبر بـtest_domain_gate.py).
# القاعدة الملزِمة لكل جامع بيانات: لا تدخل وثيقة إلا إن خدمت تخصصنا (العربية وعلومها، القرآن وعلومه، الحديث وعلومه، الفقه وأصوله،
# المنطق والجدل، العقيدة)، وبلغة فصيحة لا عامية. سياسة كل مصدر في tools/data/sources.json حقل `serve`:
#   domain: كله من التخصص (كتب تراثية) فيمرّ بعد الجودة العامة؛  gated: يمرّ ما اجتاز العتبات أدناه فقط؛  off: لا يُجمع.
import re

_DIA = re.compile('[\u064b-\u065f\u0670\u0640]')
_PREF = ('وال', 'فال', 'بال', 'كال', 'لل', 'ال', 'و', 'ف', 'ب', 'ل', 'ك')


def norm(w):
    w = _DIA.sub('', w)
    return w.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ٱ', 'ا').replace('ى', 'ي').replace('ة', 'ه')


# مصطلحات دقيقة لا تكاد ترد خارج التخصص (الكلمات العامة كـ«حكم» و«حال» و«اسم» و«سبب» مستبعدة لأن الأخبار والإعلانات تكثر منها: قيس ذلك على عيّنات حقيقية)
_RAW_TERMS = '''
حدثنا اخبرنا انبانا اسناد اسانيد راو رواه رواة صدوق متروك موضوع مرسل منقطع معلق مدلس تدليس تخريج اخرجه علل جرح تعديل صحابي تابعي مسند
فقه فقيه فقهاء مستحب مندوب مكروه اجماع ناسخ منسوخ مجتهد مقلد اجتهاد فتوي مفتي مذهب حنفي مالكي شافعي حنبلي ظاهري استحسان استصحاب عزيمه ربا فرائض
صلاه زكاه صيام قران تفسير مفسر قراءات تجويد محكم متشابه سوره
اعراب مبتدا مجرور مرفوع منصوب مجزوم نعت مضارع اشتقاق معجم بلاغه استعاره كنايه عروض قافيه
مناظره قلنا توحيد رضي
'''
TERMS = {norm(t) for t in _RAW_TERMS.split()}
# علامات العامية (استُبعد منها ما يرد فصيحًا: قوي، خالص، بقي)
_RAW_DIALECT = 'ده دي دا ايه ازاي عشان علشان مش اللي كده كدا بتاع بتاعت فين امتي دلوقتي دلوقت اهو ياعم عايز عايزه اوي'
DIALECT = {norm(t) for t in _RAW_DIALECT.split()}
_TOK = re.compile('[\u0621-\u064a\u0671-\u06d3]+')


def _base(w):
    if w in TERMS: return w
    for p in _PREF:
        if w.startswith(p) and len(w) - len(p) >= 3 and w[len(p):] in TERMS: return w[len(p):]
    return None


def score(text, limit=4000):
    """(كثافة مصطلحات التخصص لكل ألف كلمة، عدد المصطلحات المتمايزة، نسبة علامات العامية، عدد الكلمات المفحوصة)."""
    ws = [norm(w) for w in _TOK.findall(_DIA.sub('', text))[:limit]]   # التشكيل يُنزع قبل التقطيع وإلا قطّع الكلمات
    n = len(ws)
    if n < 20: return 0.0, 0, 0.0, n
    hits = 0; seen = set(); dia = 0
    for w in ws:
        b = _base(w)
        if b: hits += 1; seen.add(b)
        if w in DIALECT: dia += 1
    return round(hits * 1000 / n, 2), len(seen), round(dia / n, 4), n


DENS_MIN = 6.0      # مصطلح تخصص لكل ألف كلمة على الأقل (قيس: يمرّ ١٫٢٪ من C4 و٠٫٨٪ من FineWeb العربي و٢٫٨٪ من ويكيبيديا العربية و٣٢٪ من ويكي مصدر)
DISTINCT_MIN = 5    # خمسة مصطلحات متمايزة على الأقل
DIALECT_MAX = 0.002  # علامات العامية ≤ ٠٫٢٪ من الكلمات


def passes(text, serve='gated'):
    """(مقبول؟، سبب الرفض أو ''). serve: domain | gated | off."""
    if serve == 'off': return False, 'مصدر موقوف'
    if serve == 'domain': return True, ''
    d, k, dia, n = score(text)
    if n < 20: return False, 'قصير'
    if dia > DIALECT_MAX: return False, 'عامية'
    if d < DENS_MIN or k < DISTINCT_MIN: return False, 'خارج التخصص'
    return True, ''
