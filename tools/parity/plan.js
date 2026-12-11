// يبني سير العمل من تقرير المقارنة: المهام الناقصة فقط، مرتبة بالتبعيات ثم الأولوية ثم الحجم، موزّعة على موجات.
const fs = require('fs'), path = require('path'); const R = path.join(__dirname, '..', '..');
const spec = JSON.parse(fs.readFileSync(path.join(R, 'docs/parity/claude.spec.json'), 'utf8')), rep = JSON.parse(fs.readFileSync(path.join(R, 'docs/parity/report.json'), 'utf8')), def = JSON.parse(fs.readFileSync(path.join(R, 'docs/parity/tasks.json'), 'utf8'));
const st = {}; rep.items.forEach(i => st[i.id] = i); const W = { P0: 0, P1: 1, P2: 2 }, Z = { S: 1, M: 2, L: 3 };
const tasks = def.tasks.map(t => { const its = t.items.map(i => st[i]); const left = its.filter(i => i.status !== 'pass'); return Object.assign({}, t, { left: left.map(i => i.id), prio: Math.min(...its.map(i => W[i.prio])), evidence: left.map(i => i.id + ': ' + i.evidence), status: left.length ? 'open' : 'done' }); });
// موجات: مهمة تدخل موجة بعد موجات كل تبعياتها
const wave = {}; const byId = Object.fromEntries(tasks.map(t => [t.id, t]));
const wv = id => wave[id] !== undefined ? wave[id] : (wave[id] = byId[id].deps.length ? 1 + Math.max(...byId[id].deps.map(wv)) : 0);
tasks.forEach(t => wv(t.id));
tasks.forEach(t => t.wave = wave[t.id]);
tasks.sort((a, b) => a.wave - b.wave || a.prio - b.prio || Z[a.size] - Z[b.size] || a.id.localeCompare(b.id, 'en', { numeric: true }));
tasks.forEach((t, i) => t.order = i + 1);
const guard = rep.items.filter(i => i.status === 'pass').map(i => i.id);
const out = { at: rep.at, summary: { items: rep.items.length, pass: rep.pass, fail: rep.fail, manual: rep.manual, tasksOpen: tasks.filter(t => t.status === 'open').length }, roles: def.roles, regressionGuard: guard, tasks };
fs.writeFileSync(path.join(R, 'docs/parity/workflow.json'), JSON.stringify(out, null, 1));
fs.mkdirSync(path.join(R, 'tools/agent'), { recursive: true });
fs.writeFileSync(path.join(R, 'tools/agent/queue.json'), JSON.stringify({ at: rep.at, guard, tasks: tasks.filter(t => t.status === 'open').map(t => ({ id: t.id, title: t.title, wave: t.wave, order: t.order, size: t.size, deps: t.deps, items: t.left, files: t.files, anchors: t.anchors || [], how: t.how, evidence: t.evidence })) }, null, 1));
let md = '# سير عمل مطابقة واجهة نواة\n\nمولَّد آليًا من `tools/parity/plan.js` — لا يُحرَّر يدويًا. المصدر: `claude.spec.json` + `report.json` + `tasks.json`.\n\n';
md += `**الحال:** ${rep.pass} ناجح، ${rep.fail} ناقص، ${rep.manual} يدوي، من ${rep.items.length} بندًا. المهام المفتوحة: ${out.summary.tasksOpen}.\n\n## الأدوار\n\n` + Object.entries(def.roles).map(([k, v]) => `- **${k}:** ${v}`).join('\n') + '\n\n## المهام بترتيب التنفيذ\n\n| # | موجة | مهمة | حجم | تبعيات | بنود ناقصة | المطلوب |\n|---|---|---|---|---|---|---|\n';
tasks.forEach(t => md += `| ${t.order} | ${t.wave} | ${t.id} ${t.title} | ${t.size} | ${t.deps.join('، ') || '—'} | ${t.left.join('، ') || 'منجز'} | ${t.how} |\n`);
md += '\n## بوابة القبول لكل مهمة\n\n١) بنود المهمة تنجح في `node tools/parity/run.js`. ٢) لا يتراجع أي بند من ' + guard.length + ' بندًا ناجحًا الآن. ٣) تنجح اختبارات `nawa-parity` و`nawa-tools` و`nawa-routing` و`nawa-chat-resilience` و`nawa-distinctive`. ٤) لا يظهر نص يعلن البحث. ٥) تراجعها أنا قبل الدمج.\n';
fs.writeFileSync(path.join(R, 'docs/parity/workflow.md'), md); console.log(md.split('## المهام')[0].split('\n').slice(0, 3).join('\n')); tasks.forEach(t => console.log(t.order, 'موجة' + t.wave, t.status, t.id, t.size, t.title, '←', t.left.join(','))); 
