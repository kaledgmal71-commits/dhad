import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from takhrij_build import rows, parse, entries
from sft_data import split_text, ATAG
ok = bad = 0
def check(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('فشل:', m)
pg = [{'body': '٣٨٧٠ - عن حارثة بن مضرب، قال: دخلت على خباب، وقد اكتوى، فقال:«ما أعلم أحدا لقي من البلاء ما لقيت، لقد كنت وما أجد درهما على عهد رسول الله ﷺ ولولا أن رسول الله ﷺ نهانا لتمنيت الموت».\\n- فوائد:- قلنا: إِسناده ضعيفٌ؛ قال عباس الدُّوري: سمعت يحيى بن مَعين يقول: كل ما روى الأعمش عن أَنس، فهو مرسل، وقد رأى الأعمش أنسا. «تاريخه» (١٥٧٢).- وقال علي بن المديني: الأعمش لم يسمع من أَنس بن مالك.\\n٣٨٧١ - عن مسلم بن السائب، عن خباب بن الأرت، قال:«سألت النبي ﷺ قال: قلت: يا رسول الله، كيف نستغفر؟ قال: قل: اللهم اغفر لنا وارحمنا إنك أنت التواب الرحيم» ⦗٥٥٥⦘ (¬١).أخرجه النَّسَائي في «الكبرى» (١٠٢٢٢) قال: أخبرنا محمد بن عبد الله بن المبارك، قال: حدثنا شريح بن النعمان، قال: حدثنا فليح بن سليمان، عن هلال بن علي. وأخرجه ابن حِبَّان (٩٣١) قال: أخبرنا أبو يعلى، قال: حدثنا ابن نمير.'.replace('\\n', '\n')}]
r = list(rows(pg)); check(len(r) == 2, 'عدد الأمثلة %d' % len(r))
t = {x['task'] for _, x in r}; check(t == {'ilal', 'takhrij'}, 'المهمتان %s' % t)
for _, x in r:
    pr, an = split_text(x['text']); check(pr.endswith(ATAG + '\n') and an, 'قابل للفصل')
    check('⦗' not in x['text'] and '(¬' not in x['text'], 'علامات تحريرية')
check(r[0][0] == '٣٨٧٠' and r[1][0] == '٣٨٧١', 'الأرقام')
s, ro, fw = parse(entries(pg).__next__()[1]); check(ro == '' and fw.startswith('- قلنا') is False and 'قلنا' in fw, 'ملف الحكم')
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
