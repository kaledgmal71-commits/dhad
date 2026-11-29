# تطبيع عربي مشترك بين بناء المكتبة والخادم: نفس الدالة تُستعمل في الفهرسة والاستعلام.
import re, unicodedata
_MARKS = re.compile('[ً-ٰٟـ]')
_PRE = re.compile('^(?:وال|فال|بال|لل|ال|و|ف|ب|ل)(?=.{3,})')
def norm_text(s):
    s = unicodedata.normalize('NFKC', s)
    s = _MARKS.sub('', s)
    s = re.sub('[إأآٱ]', 'ا', s).replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي').replace('ة', 'ه')
    return s
def tokens(s):
    return [_PRE.sub('', t) for t in re.findall('[ء-ي0-9]+', norm_text(s))]
