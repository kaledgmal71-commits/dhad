const G = require('./gen_phrasings.js'), A = require('assert');
A.deepStrictEqual(G.valid(['ما حال {n}؟', 'ما حال {n}؟', 'بلا موضع', 'مرتان {n} و{n}', 'اسم {m} خطأ', '  هل   {n} ثقة  ', 'ق'], 'حال_الراوي', []), ['ما حال {n}؟', 'هل {n} ثقة']);
A.deepStrictEqual(G.valid(['مادة {r} في {lx}', 'مادة {r} فقط', '{lx} {lx} {r}'], 'معجم', []), ['مادة {r} في {lx}']);
A.deepStrictEqual(G.valid(['ما حال {n}؟'], 'حال_الراوي', ['ما حال {n}؟']), []);
A.deepStrictEqual(G.extract('هاك:\n```json\n["أ {n}","ب {n}"]\n```'), ['أ {n}', 'ب {n}']); A.deepStrictEqual(G.extract('لا شيء'), []);
A(G.prompt('تخريج', 'masri').includes('{m}') && !/[ء-ي]+ بن [ء-ي]+/.test(G.prompt('تخريج', 'masri')));
console.log('مولّد الصياغات: نجح');
