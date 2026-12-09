// سجل المهارات: كل محرك مسجَّل له بيان، وكل بيان له محرك واختبارات موجودة، والحقول مكتملة
const fs = require('fs'), path = require('path'), S = require('../tools/skills/registry.js');
let pass = 0, fail = 0;
function t(name, ok, why) { if (ok) pass++; else { fail++; console.log('FAIL', name, why || ''); } }
const s = S.status(), man = S.manifest(), ids = s.مهارات.map(x => x.id);
t('registered-count', s.مسجَّل >= 19, s.مسجَّل);
t('every-engine-has-manifest', s.مهارات.every(x => x.حالة !== 'غير_مبيَّنة'), s.مهارات.filter(x => x.حالة === 'غير_مبيَّنة').map(x => x.id).join(','));
t('no-orphan-manifest', s.بيان_بلا_محرك.length === 0, s.بيان_بلا_محرك.join(','));
t('unique-ids', new Set(man.map(m => m.id)).size === man.length);
man.forEach(m => {
  t('fields-' + m.id, m.مجال && m.إصدار && Array.isArray(m.صلاحيات) && m.صلاحيات.length && m.اختبارات.length, 'حقل ناقص');
  m.اختبارات.forEach(f => t('test-exists-' + m.id + '-' + f, fs.existsSync(path.join(__dirname, '..', f)), f));
  t('perm-valid-' + m.id, m.صلاحيات.every(p => ['read', 'write', 'exec', 'net'].includes(p)));
  t('no-false-acceptance-' + m.id, m.قبول_علمي === null || typeof m.قبول_علمي === 'object', 'قبول علمي بلا مجموعة مرجعية');
});
console.log('نجح', pass, 'فشل', fail); process.exit(fail ? 1 : 0);
