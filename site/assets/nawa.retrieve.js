// استرجاع من مكتبة النصوص المفتوحة (OpenITI) داخل المتصفح: قواعد SQLite مفهرسة FTS5 تُقرأ بطلبات جزئية، فلا خادم.
(function () {
  var BASE = 'https://huggingface.co/datasets/kaledgmal/nawa-corpus/resolve/main/nawa_';
  var SHARDS = ['fiqh', 'hadith', 'tafsir', 'rijal', 'lugha'];
  var MARKS = /[ً-ٰٟـ]/g, PRE = /^(?:وال|فال|بال|لل|ال|و|ف|ب|ل)(?=.{3,})/;
  var STOP = new Set(('ما هو هي هذا هذه ذلك التي الذي الذين في من على الي عن مع او ام لا لم لن ان انه انها كان كانت يكون هل كيف لماذا متي اين ايا اي كل بين عند بعد قبل حتي ثم قد لقد هنا هناك اذا اذ كما حكم معني تعريف شرح').split(' '));
  function norm(s) { return s.normalize('NFKC').replace(MARKS, '').replace(/[إأآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي').replace(/ة/g, 'ه'); }
  function tokens(s) { return (norm(s).match(/[ء-ي0-9]+/g) || []).map(function (t) { return t.replace(PRE, ''); }); }
  function keyTokens(q) {
    var seen = {}, out = [];
    tokens(q).forEach(function (t) { if (t.length >= 3 && !STOP.has(t) && !seen[t]) { seen[t] = 1; out.push(t); } });
    return out.sort(function (a, b) { return b.length - a.length; }).slice(0, 4);
  }
  var libP = null, dbs = {};
  function lib() { if (!libP) libP = new Promise(function (ok, no) { var s = document.createElement('script'); s.src = '/assets/vfs/nawa.vfs.js'; s.onload = ok; s.onerror = function () { libP = null; no(new Error('vfs')); }; document.head.appendChild(s); }); return libP; }
  function open(sh) {
    if (!dbs[sh]) dbs[sh] = lib().then(function () {
      var u = BASE + sh + '.db';
      return fetch(u, { headers: { Range: 'bytes=0-0' } }).then(function (r) { return r.url || u; }).then(function (fin) {
        return window.NawaVfsLib.createDbWorker([{ from: 'inline', config: { serverMode: 'full', requestChunkSize: 4096, url: fin } }], '/assets/vfs/sqlite.worker.js', '/assets/vfs/sql-wasm.wasm', 24 * 1024 * 1024);
      });
    }).catch(function (e) { delete dbs[sh]; throw e; });
    return dbs[sh];
  }
  function inflate(b) { return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).text(); }
  async function one(sh, q) {
    var w = await open(sh);
    var rows = await w.db.query('SELECT rowid AS id, bm25(f) AS s FROM f WHERE f MATCH ? ORDER BY bm25(f) LIMIT 4', [q]);
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      var c = (await w.db.query('SELECT c.page AS page, c.head AS head, c.txt AS txt, b.title AS title, b.author AS author, b.date AS date FROM chunks c JOIN books b ON b.id = c.book WHERE c.id = ?', [rows[i].id]))[0];
      if (c) out.push({ shard: sh, score: rows[i].s, title: c.title, author: c.author, date: c.date, page: c.page, head: c.head, text: await inflate(c.txt) });
    }
    return out;
  }
  // يرجع مقاطع مرتّبة بالصلة؛ كل مقطع نص حرفي مع عزوه
  async function search(query, shards, dbg) {
    var k = keyTokens(query); if (!k.length) return [];
    var q = k.map(function (t) { return '"' + t + '"'; }).join(' OR ');
    var res = await Promise.all((shards || SHARDS).map(function (s) { return one(s, q).catch(function (e) { if (dbg) throw e; return []; }); }));
    var all = [].concat.apply([], res);
    all.forEach(function (p) { var n = new Set(tokens(p.text)), h = 0; k.forEach(function (t) { if (n.has(t)) h++; }); p.hit = h / k.length; });
    all = all.filter(function (p) { return p.hit >= 0.5; });
    all.sort(function (a, b) { return b.hit - a.hit || a.score - b.score; });
    return all.slice(0, 4);
  }
  function cite(p) { return (p.title || '') + (p.author ? ' — ' + p.author : '') + (p.head ? '، ' + p.head : '') + (p.page ? '، ' + p.page : ''); }
  window.NawaRetrieve = { search: search, cite: cite, tokens: tokens, keyTokens: keyTokens };
})();
