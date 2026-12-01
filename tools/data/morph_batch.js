// تحليل صرفي دفعي لقائمة كلمات فريدة: يقرأ JSON (مصفوفة كلمات) من stdin ويكتب مصفوفة {i:رمز التغطية} — 1 إن حُلِّلت بأي وجه، 0 وإلا؛ 2 إن أخطأ المحلل.
'use strict';
const M = require('../morph_all.js');
let b = ''; process.stdin.setEncoding('utf8');
process.stdin.on('data', d => b += d).on('end', () => {
  const ws = JSON.parse(b), out = new Array(ws.length);
  for (let i = 0; i < ws.length; i++) { try { out[i] = M.analyzeWord(ws[i]).length ? 1 : 0; } catch (e) { out[i] = 2; } }
  process.stdout.write(JSON.stringify(out));
});
