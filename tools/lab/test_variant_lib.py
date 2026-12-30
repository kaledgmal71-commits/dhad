import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import variant_lib as V
rows = [
 "<|سؤال|>\nخرّج الحديث: عن محمد بن علي بن الحسين أبي جعفر، عن أُسامة بن زيد، قال: «صلى رسول الله ﷺ في البيت»\n<|جواب|>\nوفي رواية: «أن رسول الله ﷺ صلى في الكعبة». أخرجه أحمد (٢٢١٠٢) قال: حدثنا هاشم بن القاسم.",
 "<|سؤال|>\nخرّج الحديث: عن زياد بن عِلاقة، عن أُسامة بن شريك، قال: قال رسول الله ﷺ: «ما كره الله منك شيئا، فلا تفعله إذا خلوت»\n<|جواب|>\nأخرجه ابن حبان (٤٠٣) قال: أخبرنا أحمد."]
p = V.extract_pair(rows[0], minw=3); assert p and p[0].startswith('صلى') and p[1].endswith('الكعبة'), p
assert V.extract_pair(rows[1]) is None
assert V.norm('رَسُولُ اللهِ ﷺ، صَلَّى') == 'رسول الله صلي', V.norm('رَسُولُ اللهِ ﷺ، صَلَّى')
docs = ['صلى رسول الله في الكعبة', 'ما كره الله منك شيئا فلا تفعله', 'لا يملا جوف ابن ادم الا التراب', 'من يعمل خيرا فلن يكفره']
b = V.BM25(docs); assert int(b.scores('فلا تفعله اذا خلوت').argmax()) == 1
S = np.stack([b.scores('رسول الله صلى'), b.scores('جوف ابن ادم التراب')]); r = V.ranks_of_gold(S, np.array([0, 2])); assert list(r) == [1, 1], r
Sn = V.ngram_scores(['يكفره', 'الكعبه'], docs); assert int(Sn[0].argmax()) == 3 and int(Sn[1].argmax()) == 0
assert V.metrics([1, 2, 11])['r5'] == round(2 / 3, 4)
F = V.rrf(S, S); assert F.shape == S.shape
print('أدوات الاسترجاع: نجحت')
