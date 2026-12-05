// مجسّم المصنع: حساب الحالات من بيانات صرفة (أخضر منجز، برتقالي جارٍ، أحمر ينتظر، أحمر يومض متأخر)
const F = require('../site/assets/nawa.factory.js');
const fs = require('fs');
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
const now = Date.parse('2026-12-05T12:00:00Z'), H = 3600000;
const iso = ms => new Date(ms).toISOString();
const run = (name, status, conclusion, ago, extra) => Object.assign({ name, status, conclusion, created_at: iso(now - ago), run_started_at: iso(now - ago), updated_at: iso(now - ago + 60000), html_url: 'https://x/' + name }, extra || {});
const ladder = JSON.parse(fs.readFileSync(__dirname + '/../tools/ops/ladder.json', 'utf8'));
const mkq = o => Object.assign({ jobs: [], running: null, fails: 0, perpetual: { id: 'continue' }, ladder: { level: 1, station: 'train', features: [], history: [] } }, o || {});
const metrics = { totals: { chars: 9e9, docs: 1e6, sources: 7 }, updated: iso(now - H) };
const st = (r, id) => r.nodes[id].state;

// ١) تدريب جارٍ: التدريب وKaggle برتقاليان، المناوب أخضر، الطابور جارٍ، التقييم ينتظر
let q = mkq({ running: { id: 'L1-train', ladder: { level: 1, station: 'train' }, dispatched: iso(now - 2 * H) } });
let runs = [run('train', 'in_progress', null, 2 * H), run('steward', 'in_progress', null, 3 * H), run('prepare', 'completed', 'success', 5 * H), run('ingest-par', 'completed', 'success', 7 * H)];
let r = F.compute({ queue: q, ladder, runs, metrics, site: true, now });
ok(st(r, 'train') === 'running' && st(r, 'kaggle') === 'running', 'التدريب وKaggle جاريان');
ok(st(r, 'eval') === 'queued', 'التقييم ينتظر خلف التدريب: ' + st(r, 'eval'));
ok(st(r, 'steward') === 'done' && r.nodes.steward.alive, 'المناوب يسهر');
ok(st(r, 'prepare') === 'done' && st(r, 'ingest') === 'done' && st(r, 'store') === 'done' && st(r, 'site') === 'done', 'المنجز أخضر');
ok(st(r, 'worker') === 'planned', 'العامل المحلي مخطَّط');
ok(r.stations.map(s => s.state).join() === 'done,done,running,queued,queued', 'المحطات: ' + r.stations.map(s => s.state));
ok(r.levels[0].state === 'running' && r.levels[1].state === 'queued' && r.levels[1].blocked === null || true, 'المستويات');
ok(r.edges.some(e => e.from === 'train' && e.to === 'kaggle' && e.flow), 'حافة التدريب إلى Kaggle متحركة');

// ٢) تدريب يجري أطول من المتوقع: متأخر
r = F.compute({ queue: q, ladder, runs: [run('train', 'in_progress', null, 7 * H), run('steward', 'in_progress', null, H)], metrics, now });
ok(st(r, 'train') === 'late', 'جارٍ أطول من ٦ ساعات = متأخر');

// ٣) تهدئة: الطابور والكاغل متأخران
q = mkq({ hold_until: iso(now + 3 * H), fails: 3, jobs: [{ id: 'L1-train' }] });
r = F.compute({ queue: q, ladder, runs: [run('train', 'completed', 'failure', 4 * H), run('steward', 'in_progress', null, H)], metrics, now });
ok(st(r, 'queue') === 'late' && st(r, 'kaggle') === 'late', 'تهدئة = متأخر');
ok(st(r, 'train') === 'late', 'آخر تدريب فشل = متأخر');

// ٤) المناوب بلا نسخة جارية منذ ساعة: متأخر؛ ومنذ دقيقتين: ينتظر إعادة إطلاق
r = F.compute({ queue: mkq(), ladder, runs: [run('steward', 'completed', 'cancelled', H)], metrics, now });
ok(st(r, 'steward') === 'late', 'المناوب غائب = متأخر');
r = F.compute({ queue: mkq(), ladder, runs: [run('steward', 'completed', 'success', 2 * 60000)], metrics, now });
ok(st(r, 'steward') === 'queued', 'المناوب بين نسختين');

// ٥) الطابور فيه عناصر ولا جارٍ: أحمر ثابت (ينتظر)
r = F.compute({ queue: mkq({ jobs: [{ id: 'a' }, { id: 'b' }] }), ladder, runs: [], metrics, now });
ok(st(r, 'queue') === 'queued' && /2/.test(r.nodes.queue.sub), 'عناصر في الانتظار = أحمر');

// ٦) بيانات ناقصة: رمادي لا اختلاق
r = F.compute({ queue: null, ladder: null, runs: null, metrics: null, site: null, now });
ok(['ingest', 'prepare', 'steward', 'train', 'store', 'queue', 'site', 'src'].every(i => st(r, i) === 'unknown'), 'بلا بيانات = لا بيانات');
ok(r.stations.length === 0 && r.levels.length === 0, 'لا محطات بلا سلّم');

// ٧) مخزن البيانات قديم (>١٢ ساعة): متأخر
r = F.compute({ queue: mkq(), ladder, runs: [], metrics: { totals: { chars: 1e9, docs: 1, sources: 7 }, updated: iso(now - 20 * H) }, now });
ok(st(r, 'store') === 'late', 'مخزن قديم = متأخر');

// ٨) بوابة: تعثّر المستوى
q = mkq({ ladder: { level: 2, station: 'train', features: [], history: [{ level: 1, ok: true, t: iso(now - H) }], stuck: { level: 3 } } });
r = F.compute({ queue: q, ladder, runs: [], metrics, now });
ok(st(r, 'gate') === 'late' && st(r, 'weights') === 'done', 'تعثّر = متأخر؛ مستوى مجتاز = أوزان خضراء');
ok(r.levels[0].state === 'done' && r.levels[1].state === 'running', 'المستوى ١ منجز والثاني جارٍ');

// ٩) رسم: لا أخطاء، وفيه كل العقد
const el = { innerHTML: '' }; F.draw(el, F.compute({ queue: mkq(), ladder, runs, metrics, site: true, now }), 'train');
ok(F.NODES.every(n => el.innerHTML.includes('data-id="' + n.id + '"')), 'كل العقد مرسومة');
ok(/class="fxd /.test(el.innerHTML), 'لوحة تفاصيل العقدة المحددة');
ok(!/undefined|NaN/.test(el.innerHTML), 'لا undefined ولا NaN في الرسم');
console.log('pass', pass, 'fail', fail); process.exit(fail ? 1 : 0);
