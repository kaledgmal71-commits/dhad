// استرجاع من مكتبة النصوص المفتوحة (OpenITI) داخل المتصفح بلا خادم: ملفات مسطّحة تُقرأ بطلبات Range قليلة (~٥ متتابعة لكل استعلام).
(function () {
  var BASE = 'https://huggingface.co/datasets/kaledgmal/nawa-corpus/resolve/main/nawa_';
  var SHARDS = ['fiqh', 'hadith', 'tafsir', 'rijal', 'lugha', 'ilal'];
  var MARKS = /[ً-ٰٟـ]/g, PRE = /^(?:وال|فال|بال|لل|ال|و|ف|ب|ل)(?=.{3,})/;
  var STOP = new Set(('ما هو هي هذا هذه ذلك التي الذي الذين في من على الي عن مع او ام لا لم لن ان انه انها كان كانت يكون هل كيف لماذا متي اين ايا اي كل بين عند بعد قبل حتي ثم قد لقد هنا هناك اذا اذ كما حكم معني تعريف شرح كلمه لغه اصطلاح مصطلح').split(' '));
  function norm(s) { return s.normalize('NFKC').replace(MARKS, '').replace(/[إأآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي').replace(/ة/g, 'ه'); }
  function tokens(s) { return (norm(s).match(/[ء-ي0-9]+/g) || []).map(function (t) { return t.replace(PRE, ''); }); }
  function keyTokens(q) {
    var seen = {}, out = [];
    tokens(q).forEach(function (t) { if (t.length >= 3 && !STOP.has(t) && !seen[t]) { seen[t] = 1; out.push(t); } });
    return out.slice(0, 8);
  }
  var enc = new TextEncoder(), dec = new TextDecoder();
  function fnv(b) { var h = 2166136261; for (var i = 0; i < b.length; i++) h = Math.imul(h ^ b[i], 16777619) >>> 0; return h >>> 0; }
  function rng(sh, ext, a, b) { return tfetch(BASE + sh + '.' + ext, { headers: { Range: 'bytes=' + a + '-' + (b - 1) } }).then(function (r) { if (!r.ok && r.status !== 206) throw new Error('http' + r.status); return r.arrayBuffer(); }); }
  // كل طلب شبكة له مهلة: شبكة بطيئة أو مصدر محجوب لا يعلّق الجواب بلا نهاية
  var NET_MS = 9000;
  function tfetch(url, opt) { var c = new AbortController(), t = setTimeout(function () { c.abort(); }, NET_MS); opt = opt || {}; opt.signal = c.signal; return fetch(url, opt).finally(function () { clearTimeout(t); }); }
  var dirs = {};
  function dir(sh) {
    if (!dirs[sh]) dirs[sh] = tfetch(BASE + sh + '.dir').then(function (r) { if (!r.ok) throw new Error('http' + r.status); return r.arrayBuffer(); }).then(function (ab) { var h = new Uint32Array(ab, 0, 4); return { B: h[1], N: h[2], tab: new Uint32Array(ab, 16) }; }).catch(function (e) { delete dirs[sh]; throw e; });
    dirs[sh].catch(function () { delete dirs[sh]; });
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
    var top = arr.slice(0, 8);
    return Promise.all(top.map(function (x) { return chunk(sh, x.id).then(function (c) { c.score = x.s; return c; }); }));
  }
  // يرجع مقاطع مرتّبة بالصلة؛ كل مقطع نص حرفي مع عزوه
  // توجيه الأجزاء بإشارات السؤال: يُقدَّم الأنسب وتُترك البقية إن وُجدت إشارة واضحة
  function route(q) {
    var n = norm(q), r = [];
    if (/(علة|علل|معلول|معلل|اعلال|سالت ابي|الصواب|الاشبه|اختلف علي|موقوف|مرسل|ارسال|شاذ|منكر|اضطراب)/.test(n)) r.push('ilal');
    if (/(حديث|رواه|روي|اخرجه|صحيح|ضعيف|سند|اسناد|تخريج|عن النبي|قال رسول)/.test(n)) r.push('hadith');
    if (/(ترجمه|من هو|من هي|سيره|ولد|توفي|شيخه|تلاميذ|راوي|رجال|طبقه|عدالته|ثقه)/.test(n)) r.push('rijal');
    if (/(تفسير|معني ايه|معني قوله|اي القران|اياته|نزلت|سبب نزول)/.test(n)) r.push('tafsir');
    if (/(معني كلمه|في اللغه|لسان العرب|معجم|مادة|جذر|اشتقاق|مرادف|ضد |اعراب|نحو)/.test(n)) r.push('lugha');
    if (/(حكم|يجوز|حرام|حلال|شروط|اركان|واجب|سنه|مكروه|مبطلات|نواقض|فقه|اصول|قياس|نسخ|دليل|اجماع|مذهب)/.test(n)) r.push('fiqh');
    return r.length ? r : null;
  }
  async function search(query, shards, dbg) {
    var k = keyTokens(query); if (!k.length) return [];
    if (!shards) shards = route(query);
    var res = await Promise.all((shards || SHARDS).map(function (s) { return one(s, k).catch(function (e) { if (dbg) throw e; return []; }); }));
    var all = [].concat.apply([], res);
    all.forEach(function (p) {
      var tk = tokens(p.text), pos = {}, h = 0, w = 0;
      tk.forEach(function (t, i) { if (k.indexOf(t) >= 0) (pos[t] || (pos[t] = [])).push(i); });
      var tt = new Set(tokens((p.title || '') + ' ' + (p.author || '') + ' ' + (p.head || ''))), extra = 0; k.forEach(function (t) { if (!pos[t] && tt.has(t)) extra++; });
      var ks = Object.keys(pos); h = (ks.length + extra) / k.length; p.hit = h;
      // أقصر نافذة تضم كل الكلمات الموجودة: القرب يرجّح المقطع الذي يتناول الموضوع نفسه
      var ev = []; ks.forEach(function (t) { pos[t].forEach(function (i) { ev.push([i, t]); }); }); ev.sort(function (a, b) { return a[0] - b[0]; });
      var cnt = {}, have = 0, l = 0, best = 1e9;
      for (var r = 0; r < ev.length; r++) { var t1 = ev[r][1]; if (!cnt[t1]) have++; cnt[t1] = (cnt[t1] || 0) + 1; while (have === ks.length) { best = Math.min(best, ev[r][0] - ev[l][0] + 1); var t0 = ev[l][1]; cnt[t0]--; if (!cnt[t0]) have--; l++; } }
      p.span = best;
      p.final = p.score * (1 + 2 / (1 + Math.max(0, best - ks.length) / 6)) * (0.5 + h);
    });
    all = all.filter(function (p) { return k.length <= 3 ? p.hit >= 0.99 : p.hit >= 0.6; });
    all.sort(function (a, b) { return b.final - a.final; });
    return all.slice(0, 4);
  }
  function cite(p) { return (p.title || '') + (p.author ? ' — ' + p.author : '') + (p.head ? '، ' + p.head : '') + (p.page ? '، ' + p.page : ''); }
  window.NawaRetrieve = { route: route, search: search, cite: cite, tokens: tokens, keyTokens: keyTokens };
})();
