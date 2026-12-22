# اختبار محلي بلا torch: باني الضبط المسنود + الحَكَم + تحويل مخرجات التقطير. يفشل (خروج ≠ ٠) عند أي خلل.
import os, sys, json, struct, zlib, random, subprocess, tempfile, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sft_data import eval_heldout, is_heldout, render, split_text, sources_of, judge, summarize, from_distill, ABSTAIN, OPEN, QTAG, ATAG
fail = []
def check(c, m):
    if not c: fail.append(m); print('✗', m)
rnd = random.Random(3); L = 'ابتثجحخدذرزسشصضطظعغفقكلمنهويء'
vocab = [''.join(rnd.choice(L) for _ in range(rnd.randint(2, 7))) for _ in range(3000)]; wt = [1 / (i + 1) for i in range(3000)]
d = tempfile.mkdtemp(); recs = []; offs = [0]
for i in range(500):
    txt = ' '.join(rnd.choices(vocab, wt, k=rnd.randint(90, 220)))
    meta = '\x1f'.join(['كتاب رقم %d من التراث' % i, 'مؤلف', '', '', 'ج1 ص%d' % i]).encode()
    r = struct.pack('<H', len(meta)) + meta + zlib.compress(txt.encode()); recs.append(r); offs.append(offs[-1] + len(r))
open(d + '/nawa_t.chk', 'wb').write(b''.join(recs)); open(d + '/nawa_t.cix', 'wb').write(struct.pack('<%dI' % len(offs), *offs))
p = subprocess.run([sys.executable, os.path.join(HERE, 'sft_build.py'), d, d + '/o.jsonl', 't', '600', d + '/h.jsonl'], capture_output=True, text=True, env=dict(os.environ, WORDS='60'))
print(p.stdout.strip(), p.stderr[-300:]); check(p.returncode == 0, 'الباني فشل')
rows = [json.loads(l) for l in open(d + '/o.jsonl', encoding='utf8')]; hrows = [json.loads(l) for l in open(d + '/h.jsonl', encoding='utf8')]
check(len(rows) >= 550, 'عدد الصفوف قليل %d' % len(rows)); check(len(hrows) >= 20, 'المحجوز قليل %d' % len(hrows))
tasks = {t: sum(1 for r in rows if r['task'] == t) for t in ('locate', 'attribute', 'continue', 'abstain')}; print(tasks)
check(all(v > 40 for v in tasks.values()), 'مهمة شبه غائبة %s' % tasks)
def run(rows, mutate=None):
    items = []
    for r in rows:
        prompt, ans = split_text(r['text']); pred = ans if mutate is None else mutate(r['task'], prompt, ans)
        items.append((r['task'], judge(r['task'], prompt, ans, pred)))
    return summarize(items)
# ١) الصيغة: انقسام سليم وسياق واحد قبل «<|جواب|>»
for r in rows[:200]:
    pr, a = split_text(r['text']); check(pr.endswith(ATAG + '\n') and pr.startswith(OPEN + '\n') and QTAG in pr and a.strip() != '' and ATAG not in a, 'صيغة فاسدة');
    check(1 <= len(sources_of(pr)) <= 4 and set(sources_of(pr)) == set(range(1, len(sources_of(pr)) + 1)), 'ترقيم المصادر')
# ٢) الأجوبة المرجعية: الحَكَم يعطيها الدرجة الكاملة
S = run(rows); print('مرجع→', json.dumps(S['all'], ensure_ascii=False))
check(S['all']['faithful'] == 1 and S['all']['exact'] == 1 and S['all']['responded'] == 1, 'المرجع لا يجتاز الحَكَم')
check(S['abstain']['abstained'] == 1 and S['locate']['source_ok'] == 1 and S['attribute']['source_ok'] == 1 and S['continue']['source_ok'] == 1, 'مقاييس المهام للمرجع')
# ٣) المفتاح فريد، والامتناع غائب فعلًا، والاقتباس في المصدر الصحيح حصرًا
for r in rows:
    pr, a = split_text(r['text']); ss = sources_of(pr); g = re.search(r'\[(\d+)\]\s*\.?\s*$', a)
    if r['task'] == 'locate':
        key = re.search(r'«([^»]+)»؟', pr.split(QTAG)[1]).group(1); check(sum(x.count(key) for x in ss.values()) == 1 and key in ss[int(g.group(1))], 'مفتاح الموضع ملتبس')
    if r['task'] == 'abstain':
        key = re.search(r'«([^»]+)»؟', pr.split(QTAG)[1]).group(1); check(all(key not in x for x in ss.values()), 'امتناع والنص موجود')
# ٤) أجوبة فاسدة يجب أن يكشفها الحَكَم
def wrong_src(t, pr, a):
    m = re.search(r'\[(\d+)\]', a); n = len(sources_of(pr))
    return a if not m else a[:m.start()] + '[%d]' % (int(m.group(1)) % n + 1) + a[m.end():]
S2 = run(rows, wrong_src); print('إحالة خاطئة→', json.dumps({k: (v['source_ok'], v['faithful']) for k, v in S2.items()}, ensure_ascii=False))
check(S2['locate']['source_ok'] < 0.1 and S2['continue']['source_ok'] < 0.1 and S2['attribute']['source_ok'] < 0.1, 'الحَكَم لا يكشف الإحالة الخاطئة')
check(S2['locate']['faithful'] < 0.9, 'نقل من مصدر آخر يجب ألا يُعدّ أمينًا')
def halluc(t, pr, a):
    if t in ('locate', 'continue'): return a.replace(a.split()[2], 'كلمةمختلقة', 1) if len(a.split()) > 4 else a
    return a
S3 = run(rows, halluc); print('اختلاق→', json.dumps({k: v['faithful'] for k, v in S3.items()}, ensure_ascii=False))
check(S3['locate']['faithful'] < 0.1 and S3['continue']['faithful'] < 0.1, 'الحَكَم لا يكشف الاختلاق')
S4 = run(rows, lambda t, pr, a: ABSTAIN); print('امتناع دائم→ امتنع', S4['all']['abstained'], 'امتناع صحيح', S4['abstain']['source_ok'])
check(S4['abstain']['source_ok'] == 1 and S4['locate']['exact'] == 0, 'الامتناع الدائم')
S5 = run(rows, lambda t, pr, a: 'نص عشوائي'); check(S5['all']['responded'] < 0.3 and S5['locate']['faithful'] == 0, 'جواب بلا صيغة')
# ٥) تحويل التقطير: اقتباس غير حرفي يُرفض، والحرفي يُقبل مع مشتّتات وإحالة صحيحة
pa = 'قال العلماء إن الصلاة عماد الدين وإن من تركها فقد هدم الدين وهذا نص طويل يكفي ليكون مقطعًا صالحًا للاختبار'
pb = 'وقال آخرون إن الزكاة قرينة الصلاة في كتاب الله وهي حق المال وهذا مقطع آخر يصلح مشتتًا في الاختبار الطويل'
def E(text, q, a, s): return dict(task='synth', source=s, messages=[dict(role='system', content='x'), dict(role='user', content='المصدر:\n' + text + '\n\nالسؤال: ' + q), dict(role='assistant', content=a + '\n— ' + s)])
dr = [E(pa, 'ما منزلة الصلاة؟', 'الصلاة «عماد الدين» عندهم.', 'كتاب الصلاة — مؤلف، ج1 ص1'), E(pb, 'ما قرين الصلاة؟', 'هي «قرينة الصلاة» في الكتاب.', 'كتاب الزكاة — مؤلف، ج2 ص2'), E(pa, 'سؤال فاسد', 'جملة فيها «اقتباس مختلق غير موجود».', 'كتاب')]
cv = from_distill(dr, random.Random(1)); check(len(cv) == 2, 'التحويل: توقعت صفين مقبولين وجدت %d' % len(cv))
items = []
for t, pr, a in cv:
    ss = sources_of(pr); n = int(re.search(r'\[(\d+)\]\s*$', a).group(1)); check(n in ss, 'إحالة التقطير خارج المصادر')
    items.append((t, judge(t, pr, a, a)))
check(summarize(items)['all']['faithful'] == 1 and summarize(items)['all']['source_ok'] == 1, 'حَكَم التقطير')
# ٩) التقييم على المحجوز: مولِّد يعيد المرجع يجتاز، ومولِّد فارغ يفشل، ولا يُحكم إلا على المحجوز
gold = {split_text(r['text'])[0]: split_text(r['text'])[1] for r in rows}
E1 = eval_heldout(lambda p: gold[p], rows, 300); E0 = eval_heldout(lambda p: '', rows, 300)
nh = sum(1 for r in rows if is_heldout(split_text(r['text'])[0])); print('محجوز', nh, E1['all']['n'])
check(nh >= 3 and E1['all']['n'] == min(nh, 300) and E1['all']['faithful'] == 1 and E1['all']['responded'] == 1, 'مولِّد المرجع على المحجوز')
print(E0); check(E0['all']['responded'] < E1['all']['responded'] or E0['all']['faithful'] < 1 or all(k == 'abstain' for k in E0 if k != 'all'), 'مولِّد فارغ يفشل')
# الأمثلة الإضافية: تُقرأ من ملفات المستودعات، والتالف يُرفض والمفقود لا يوقف شيئًا بل يُبلَّغ عنه
import tempfile
from sft_data import extra_rows, DEFAULT_EXTRA, QTAG, ATAG
_d = tempfile.mkdtemp(); _f = _d + '/a.jsonl'
open(_f, 'w', encoding='utf8').write(json.dumps({'task': 'takhrij', 'shard': 'takhrij', 'text': QTAG + '\nس\n' + ATAG + '\nج'}, ensure_ascii=False) + '\n' + 'ليس json\n' + json.dumps({'text': 'بلا علامة جواب'}, ensure_ascii=False) + '\n')
_log = []
_rows = list(extra_rows('r:a.jsonl,r:غائب.jsonl', lambda rp, fp: _f if fp == 'a.jsonl' else (_ for _ in ()).throw(FileNotFoundError(fp)), _log.append))
check(len(_rows) == 1 and any('1 صالحة، 2 مرفوضة' in m for m in _log) and any('تعذّر تحميل' in m for m in _log), 'أمثلة إضافية: صالح واحد، رفض التالف، تبليغ عن المفقود (%s)' % _log)
check(list(extra_rows('', None)) == [], 'مواصفة فارغة تعطّل الأمثلة الإضافية')
check('takhrij_sft.jsonl' in DEFAULT_EXTRA and 'musnad_sft.jsonl' in DEFAULT_EXTRA, 'المسار الافتراضي يضم التخريج وضبط المسند')
check('narrators_sft.jsonl' in DEFAULT_EXTRA, 'المسار الافتراضي يضم حال الراوي وأقوال النقاد')
# مقياس التخريج والحكم والعلة: التوليد الحر يُقاس بما يُتحقَّق منه آليًّا (مصادر، أرقام، نقّاد، كلمة الحكم)
from sft_data import judge_gen, eval_gen, split_text as _sp, QTAG as _Q, ATAG as _A
_gt = 'أخرجه ابن ماجة (٤٢١)، والتِّرمِذي (٥٧) عن محمد بن بشار. و «عبد الله بن أحمد» ٥/ ١٣٦ (٢١٥٥٨) قال: حدثني محمد بن المثنى. و «ابن خزيمة» (١٢٢) قال: حدثنا محمد بن بشار.'
_gi = 'قلنا: إِسناده ضعيفٌ؛ قال عباس بن محمد الدُّوري: سمعت يحيى بن مَعين يقول: خارجة بن مصعب، ليس بثقة. «تاريخه» (١٧٢٦). - وقال البخاري: خارجة تركه وكيع. «التاريخ الكبير» ٣/ ٢٠٥.'
j = judge_gen('takhrij', _gt, _gt); check(j['cite_recall'] == 1 and j['cite_precision'] == 1 and j['num_hit'] == 1 and j['responded'] == 1, 'تخريج مطابق للمرجع يحصل على الكمال (%s)' % j)
j = judge_gen('takhrij', _gt, _gt.replace('٤٢١', '٩٩٩').replace('٥٧', '٨٨')); check(j['cite_recall'] == 1 and j['num_hit'] < 1, 'أسماء المصادر صحيحة بأرقام خاطئة: يُعاقَب الرقم لا الاسم (%s)' % j)
j = judge_gen('takhrij', _gt, 'أخرجه مسلم (٥٠) والنسائي (٦٠) عن فلان بن فلان في الصحيح'); check(j['cite_recall'] == 0 and j['cite_precision'] == 0, 'مصادر غير المرجع: استدعاء ودقة صفر (%s)' % j)
j = judge_gen('ilal', _gi, _gi); check(j['critic_recall'] == 1 and j['verdict_ok'] == 1 and j['cite_recall'] == 1, 'حكم وعلة مطابقان (%s)' % j)
j = judge_gen('ilal', _gi, _gi.replace('ضعيفٌ', 'صحيحٌ')); check(j['verdict_ok'] == 0 and j['critic_recall'] == 1, 'كلمة حكم مخالفة تُحسب خطأ (%s)' % j)
j = judge_gen('ilal', _gi, ''); check(j['responded'] == 0 and j['critic_recall'] == 0, 'جواب فارغ لا يُعدّ إجابة (%s)' % j)
_rows = [{'task': 'takhrij', 'shard': 'takhrij', 'text': _Q + '\nخرّج\n' + _A + '\n' + _gt}, {'task': 'ilal', 'shard': 'takhrij', 'text': _Q + '\nحكم\n' + _A + '\n' + _gi}]
_ref = {_sp(r['text'])[0]: _sp(r['text'])[1] for r in _rows}
_gh = 'طبقته في التقريب: التاسعة. رتبته عند ابن حجر: ثقة عابد. وفاته: 220 هـ، وقيل: 221 هـ.'
j = judge_gen('rawi_hukm', _gh, _gh); check(j['rank_ok'] == 1 and j['tabaqa_ok'] == 1 and j['death_ok'] == 1, 'حال الراوي مطابق (%s)' % j)
j = judge_gen('rawi_hukm', _gh, 'طبقته في التقريب: العاشرة. رتبته عند ابن حجر: صدوق. وفاته: 220 هـ.'); check(j['rank_ok'] == 0 and j['tabaqa_ok'] == 0 and j['death_ok'] == 1, 'رتبة وطبقة خاطئتان ووفاة صحيحة (%s)' % j)
_gj = '- وقال أبو حاتم الرازي: صدوق. «إكمال تهذيب الكمال (2/ 29)»\n- قال أبو داود: ثقة «تهذيب الكمال (2/ 301)»'
j = judge_gen('rawi_jarh', _gj, _gj); check(j['critic_recall'] == 1 and j['src_recall'] == 1, 'أقوال النقاد مطابقة (%s)' % j)
j = judge_gen('rawi_jarh', _gj, '- قال أبو داود: ثقة «تهذيب الكمال (2/ 301)»'); check(j['critic_recall'] == 0.5 and j['src_recall'] == 0.5, 'ناقد واحد من اثنين (%s)' % j)
j = judge_gen('tarjih', 'والأصح أنه لا بد من الإيجاب والقبول', 'والأصح أنه لا بد من الإيجاب والقبول'); check(j['f1'] == 1.0, 'f1 للترجيح المطابق')
j = judge_gen('fatwa', 'ينتقض وضوؤه عند الحنابلة', 'لا ينتقض وضوؤه'); check(0 < j['f1'] < 1, 'f1 جزئي للفتوى (%s)' % j['f1'])
check('discourse_sft.jsonl' in DEFAULT_EXTRA, 'المسار الافتراضي يضم أمثلة الخطاب')
_E1 = eval_gen(lambda pr: _ref[pr], _rows); _E0 = eval_gen(lambda pr: '', _rows)
check(_E1['takhrij']['cite_recall'] == 1 and _E1['ilal']['verdict_ok'] == 1 and _E0['takhrij']['responded'] == 0, 'eval_gen: مولِّد المرجع كامل والفارغ صفر')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
