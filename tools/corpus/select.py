# اختيار كتب المكتبة من بيانات OpenITI الوصفية: نسخ أولية مصحَّحة بلا OCR ولا مخطوطات ولا مصادر شيعية، موزَّعة على أجزاء بحسب النوع.
# الاستعمال: python3 select.py META.tsv SHARD OUT_DIR   → OUT_DIR/paths.txt و OUT_DIR/books.json
import csv, sys, re, json, os
csv.field_size_limit(10**9)
SHARDS = {
 'fiqh':   ['_FIQH', '_FATAWA', '_USUL', '_QAWACID', '_MASAIL', '_AHKAM', '_ADILLA', '_SHAFICI', '_HANAFI', '_MALIKI', '_HANBALI', '_RUDUD', '_QADA', '_ZAHIRI'],
 'hadith': ['_HADITH', '_SHARH', '_TAKHRIJ', '_CILAL', '_MUSTALAHAT', '_MASANID', '_SUNAN', '_SAHIH', '_GHARIB', '_DACIF', '_MAWDUC', '_MUSHKIL', '_THIQAT'],
 'rijal':  ['_TARAJIM', '_TABAQAT', '_WAFAYAT', '_ASHAB', '_ANSAB', '_SIRA', '_SHAMAIL', '_TARIKH'],
 'tafsir': ['_TAFSIR', '_QURAN', '_QIRAAT', '_TAJWID', '_CAQAID', '_CULUM', '_MILAL', '_FIRAQ', '_MANTIQ'],
 'lugha':  ['_NAHW', '_SARF', '_LUGHA', '_BALAGHA', '_MACAJIM', '_FASAHA', '_AMTHAL', '_CARUD', '_SHICR', '_ADAB'],
}
PRIORITY = ['fiqh', 'hadith', 'tafsir', 'lugha', 'rijal']   # أي كتاب ذي وسوم متعددة يذهب إلى أول جزء مطابق
meta, shard, out = sys.argv[1:4]
rows = list(csv.DictReader(open(meta, encoding='utf8'), delimiter='\t'))
sel = []
for r in rows:
    if r['status'] != 'pri' or r['uncorrected_OCR'] == 'True' or r['subcorpus'] != 'ara' or r['language'] != 'ara': continue
    t = r['tags']
    if re.search(r'Shia|_SHICI|_TWELVERS|_MAKHTUTAT|_IMAM\b', t): continue
    g = set(re.findall(r'_[A-Z_]+', t))
    mine = next((s for s in PRIORITY if g & set(SHARDS[s])), None)
    if mine == shard: sel.append(r)
os.makedirs(out, exist_ok=True)
open(out + '/paths.txt', 'w').write('\n'.join('/' + r['local_path'] for r in sel) + '\n')
json.dump([{'uri': r['version_uri'], 'title': r['title_ar'].split('::')[0].strip(), 'author': r['author_ar'].split('::')[0].strip(), 'date': r['date'], 'path': r['local_path'], 'chars': int(r['char_length'] or 0), 'tags': r['tags'][:200]} for r in sel], open(out + '/books.json', 'w', encoding='utf8'), ensure_ascii=False)
print(shard, 'books', len(sel), 'chars M', round(sum(int(r['char_length'] or 0) for r in sel) / 1e6))
