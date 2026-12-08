const M = require('../morph_all.js'), ws = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const ok = []; let single = 0;
for (const w of ws) { let a = []; try { a = M.analyzeWord(w); } catch (e) {} if (a.length) { ok.push(w); if (a.length === 1) single++; } }
console.log(JSON.stringify({ ok, single: +(single / Math.max(1, ok.length)).toFixed(3) }));
