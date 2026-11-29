// استرجاع من مكتبة النصوص المفتوحة (OpenITI) داخل المتصفح بلا خادم: ملفات مسطّحة تُقرأ بطلبات Range قليلة (~٥ متتابعة لكل استعلام).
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
    return out.slice(0, 8);
  }
  var enc = new TextEncoder(), dec = new TextDecoder();
  function fnv(b) { var h = 2166136261; for (var i = 0; i < b.length; i++) h = Math.imul(h ^ b[i], 16777619) >>> 0; return h >>> 0; }
  function rng(sh, ext, a, b) { return fetch(BASE + sh + '.' + ext, { headers: { Range: 'bytes=' + a + '-' + (b - 1) } }).then(function (r) { if (!r.ok && r.status !== 206) throw new Error('http' + r.status); return r.arrayBuffer(); }); }
  var dirs = {};
  function dir(sh) {
    if (!dirs[sh]) dirs[sh] = fetch(BASE + sh + '.dir').then(function (r) { if (!r.ok) throw new Error('http' + r.status); return r.arrayBuffer(); }).then(function (ab) { var h = new Uint32Array(ab, 0, 4); return { B: h[1], N: h[2], tab: new Uint32Array(ab, 16) }; }).catch(function (e) { delete dirs[sh]; throw e; });
    return dirs[sh];
  }
  async function lookup(sh, d, t) {
    var tb = enc.encode(t), b = fnv(tb) & (d.B - 1), a0 = d.tab[b], a1 = d.tab[b + 1];
    if (a1 <= a0) return null;
    var u = new Uint8Array(await rng(sh, 'lex', a0, a1)), dv = new DataView(u.buffer), i = 0;
    while (i < u.length) {
      var L = u[i], s = dec.decode(u.subarray(i + 1, i + 1 + L)), o = i + 1 + L;
      if (s === t) return { off: dv.getUint32(o, true), len: dv.getUint32(o + 4, true), df: dv.getUint32(o + 8, true) };
      i = o + 12;
    }
    return null;
  }
  async function postings(sh, e) {
    var u = new Uint8Array(await rng(sh, 'pst', e.off, e.off + e.len)), ids = [], cur = 0, sft = 0, d = 0;
    for (var i = 0; i < u.length; i++) { d |= (u[i] & 127) << sft; if (u[i] & 128) sft += 7; else { cur += d; ids.push(cur); d = 0; sft = 0; } }
    return ids;
  }
  function inflate(b) { return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).text(); }
  async function chunk(sh, id) {
    var ix = new Uint32Array(await rng(sh, 'cix', id * 4, id * 4 + 8)), u = new Uint8Array(await rng(sh, 'chk', ix[0], ix[1])), ml = u[0] | (u[1] << 8);
    var m = dec.decode(u.subarray(2, 2 + ml)).split('\x1f');
    return { shard: sh, title: m[0], author: m[1], date: m[2], head: m[3], page: m[4], text: await inflate(u.subarray(2 + ml)) };
  }
  async function one(sh, k) {
    var d = await dir(sh), es = await Promise.all(k.map(function (t) { return lookup(sh, d, t).catch(function () { return null; }); }));
    var use = [], cand = {};
    es.forEach(function (e, i) { if (e && e.len > 0) use.push({ e: e, w: Math.log(d.N / e.df) }); });
    if (!use.length) return [];
    var lists = await Promise.all(use.map(function (x) { return postings(sh, x.e); }));
    lists.forEach(function (ids, i) { ids.forEach(function (id) { var c = cand[id] || (cand[id] = { n: 0, s: 0 }); c.n++; c.s += use[i].w; }); });
    var need = Math.min(2, use.length), arr = Object.keys(cand).map(function (id) { return { id: +id, n: cand[id].n, s: cand[id].s }; }).filter(function (x) { return x.n >= need; });
    arr.sort(function (a, b) { return b.s - a.s; });
    var top = arr.slice(0, 4);
    return Promise.all(top.map(function (x) { return chunk(sh, x.id).then(function (c) { c.score = x.s; return c; }); }));
  }
  // يرجع مقاطع مرتّبة بالصلة؛ كل مقطع نص حرفي مع عزوه
  async function search(query, shards, dbg) {
    var k = keyTokens(query); if (!k.length) return [];
    var res = await Promise.all((shards || SHARDS).map(function (s) { return one(s, k).catch(function (e) { if (dbg) throw e; return []; }); }));
    var all = [].concat.apply([], res);
    all.forEach(function (p) { var n = new Set(tokens(p.text)), h = 0; k.forEach(function (t) { if (n.has(t)) h++; }); p.hit = h / k.length; });
    all = all.filter(function (p) { return p.hit >= 0.5; });
    all.sort(function (a, b) { return b.hit - a.hit || b.score - a.score; });
    return all.slice(0, 4);
  }
  function cite(p) { return (p.title || '') + (p.author ? ' — ' + p.author : '') + (p.head ? '، ' + p.head : '') + (p.page ? '، ' + p.page : ''); }
  window.NawaRetrieve = { search: search, cite: cite, tokens: tokens, keyTokens: keyTokens };
})();
