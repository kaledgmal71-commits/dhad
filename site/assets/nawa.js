(function () {
  var $ = function (s) { return document.querySelector(s); };
  var ls = function (k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
  var el = function (tag, cls, txt) { var d = document.createElement(tag); if (cls) d.className = cls; if (txt !== undefined) d.textContent = txt; return d; };
  var PX = {};

  // السمة
  var cur = ls('dhad.site.theme'); if (cur) document.documentElement.setAttribute('data-theme', cur);
  $('#theme').onclick = function () {
    var d = document.documentElement, dark = d.getAttribute('data-theme') === 'dark' || (!d.getAttribute('data-theme') && matchMedia('(prefers-color-scheme:dark)').matches);
    var n = dark ? 'light' : 'dark'; d.setAttribute('data-theme', n); ls('dhad.site.theme', n);
  };

  // ===== عامل نواة =====
  // يتعافى العامل وحده: فشل تحميل عابر (شبكة، ذاكرة مؤقتة قديمة) لا يترك الصفحة معطّلة حتى تُعاد؛ تُعاد التهيئة بعامل جديد،
  // وبعد فشل المحاولات يُصلَح التخزين المؤقت مرة واحدة في الجلسة وتُعاد الصفحة. وسبب العطل الحقيقي يظهر بدل عبارة عامة.
  var worker = null, seq = 0, pend = {}, initP = null, bootWhy = '';
  function failAll(w, err) { Object.keys(pend).forEach(function (k) { if (pend[k].w === w) { pend[k].rej(err); delete pend[k]; } }); }
  function spawn() {
    var w = new Worker('/assets/nawa.worker.js');
    w.onmessage = function (e) {
      var m = e.data; if (m && m.boot === false) { bootWhy = m.e || ''; return; }
      var p = pend[m.id]; if (!p) return; delete pend[m.id]; if (m.ok) p.res(m.r); else p.rej(new Error(m.e));
    };
    w.onerror = function (e) {
      var why = bootWhy || (e && e.message) || ('تعذّر تشغيل محرك نواة' + (e && e.filename ? ' (' + String(e.filename).split('/').pop() + (e.lineno ? ':' + e.lineno : '') + ')' : ''));
      var err = new Error(why); err.dead = true; if (worker === w) worker = null; try { w.terminate(); } catch (x) {} failAll(w, err);
    };
    return w;
  }
  function post(a, x, y) { return new Promise(function (res, rej) { if (!worker) worker = spawn(); var id = ++seq; pend[id] = { res: res, rej: rej, w: worker }; worker.postMessage({ id: id, a: a, x: x, y: y }); }); }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function repair() {
    var ss = null; try { ss = window.sessionStorage; if (ss.getItem('nawa.repaired')) return Promise.resolve(false); ss.setItem('nawa.repaired', '1'); } catch (e) { return Promise.resolve(false); }
    var jobs = [];
    if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) jobs.push(navigator.serviceWorker.getRegistrations().then(function (rs) { return Promise.all(rs.map(function (r) { return r.unregister(); })); }));
    if (window.caches && caches.keys) jobs.push(caches.keys().then(function (ks) { return Promise.all(ks.map(function (k) { return caches.delete(k); })); }));
    return Promise.all(jobs).then(function () { location.reload(); return new Promise(function () {}); }, function () { return false; });
  }
  function attempt(n) {
    return post('تهيئة').catch(function (e) {
      if (worker) { try { worker.terminate(); } catch (x) {} worker = null; }
      if (n >= 2) { initP = null; return repair().then(function () { throw e; }); }
      return wait(600 * (n + 1)).then(function () { return attempt(n + 1); });
    });
  }
  function init() { return initP || (initP = attempt(0)); }
  function call(a, x, y) {
    if (a === 'تهيئة') return init();
    return init().then(function () {
      return post(a, x, y).catch(function (e) {
        if (!e || !e.dead) throw e;   // مات العامل بعد التهيئة: عامل جديد وتهيئة جديدة ثم محاولة أخيرة واحدة
        initP = null; return init().then(function () { try { restoreDocs(); } catch (x2) {} return post(a, x, y); });
      });
    });
  }
  var ready = init();
  window.NawaCore = { call: call, ready: ready, init: init };
  ready.then(restoreDocs, function () {});

  // ===== ملفات المستخدم (تُحفظ في المتصفح فقط) =====
  var docs = {}, attached = {}, idb = null, queue = Promise.resolve();
  function openDB() {
    return new Promise(function (res) {
      try { var r = indexedDB.open('nawa', 2); r.onupgradeneeded = function () { var d = r.result; if (!d.objectStoreNames.contains('docs')) d.createObjectStore('docs', { keyPath: 'name' }); if (!d.objectStoreNames.contains('handles')) d.createObjectStore('handles', { keyPath: 'name' }); }; r.onsuccess = function () { res(r.result); }; r.onerror = function () { res(null); }; } catch (e) { res(null); }
    });
  }
  function dbDo(mode, fn, store) { return openDB().then(function (db) { if (!db) return null; return new Promise(function (res) { var tx = db.transaction(store || 'docs', mode), st = tx.objectStore(store || 'docs'), q = fn(st); tx.oncomplete = function () { res(q && q.result); }; tx.onerror = function () { res(null); }; }); }); }
  // الربط (link): مكتبة دائمة تُحفظ في المتصفح وتُفهرس تلقائيًا؛ الإرفاق (attach): ملف عابر للمحادثة الحالية يُحلَّل كاملًا
  var fileMode = 'attach', dirMode = 'link';
  function sendDoc(name, r, mode) { var base = mode === 'attach' ? 'مرفق' : 'مستند'; return call(r.kind === 'docx' ? base + '_docx' : r.kind === 'html' ? base + '_html' : base, name, r.content); }
  // الربط كموصّل: مراجع للملفات لا نسخ لمحتواها. لا يُقرأ ملف ولا يُفهرَس عند الربط؛ يُجلب عند الحاجة وحدها، كما يُجلب ملف من مستودع.
  var linked = {};
  function saveNames() { try { ls('nawa.linkNames', JSON.stringify(Object.keys(linked).slice(0, 3000))); } catch (e) {} }
  function syncLinked() { saveNames(); call('عدد_مربوط', Object.keys(linked).length).catch(function () {}); lastSel = null; }
  function addLinked(path, size, ref) { linked[path] = { size: size, file: ref.file, fh: ref.fh }; docs['link:' + path] = { name: path, mode: 'link', state: 'ok', size: size }; }
  function supportedName(n) { return !!window.NawaFiles.supported[window.NawaFiles.ext(n)]; }
  function walkDir(dh, base, st) {
    var run = (async function rec(d, pre) {
      for await (var en of d.entries()) {
        if (st.n >= 5000) return;
        var nm = en[0], h = en[1];
        if (h.kind === 'directory') await rec(h, pre + nm + '/');
        else if (supportedName(nm)) { var pth = (pre + nm).replace(/#/g, '＃'); st.n++; addLinked(pth, 0, { fh: h }); }
      }
    })(dh, base + '/');
    return run;
  }
  function useHandle(h, rec) {
    var st = { n: 0 }; delete docs['link:' + rec.name + '/'];
    return walkDir(h, h.name, st).then(function () { syncLinked(); renderDocs(); });
  }
  function restoreDocs() {
    // محتوى مخزَّن بنسخ قديمة: لا يحتفظ الربط بمحتوى بعد الآن
    dbDo('readwrite', function (st) { return st.clear(); });
    var names = []; try { names = JSON.parse(ls('nawa.linkNames') || '[]'); } catch (e) {}
    return dbDo('readonly', function (st) { return st.getAll(); }, 'handles').then(function (hs) {
      (hs || []).forEach(function (rec) {
        var h = rec.handle; if (!h || !h.queryPermission) return;
        h.queryPermission({ mode: 'read' }).then(function (p) {
          if (p === 'granted') return useHandle(h, rec);
          docs['link:' + rec.name + '/'] = { name: rec.name + '/', mode: 'link', state: 'bad', note: 'مجلد مربوط — يحتاج إذن الوصول', size: 0, grant: function () { return h.requestPermission({ mode: 'read' }).then(function (q) { if (q === 'granted') return useHandle(h, rec); }); } };
          renderDocs();
        }).catch(function () {});
      });
      if (!(hs && hs.length)) names.forEach(function (n) { if (!linked[n]) docs['link:' + n] = { name: n, mode: 'link', state: 'bad', note: 'أعد اختيار المجلد لاستئناف الوصول', size: 0 }; });
      renderDocs();
    });
  }
  function pickDir() {
    fileMode = 'link'; dirMode = 'link';
    if (!window.showDirectoryPicker) { $('#dirIn').click(); return; }
    window.showDirectoryPicker({ mode: 'read' }).then(function (h) {
      var rec = { name: h.name, handle: h };
      dbDo('readwrite', function (st) { return st.put(rec); }, 'handles');
      return useHandle(h, rec);
    }).catch(function () {});
  }
  // جلب ما يخص المهمة من الملفات المربوطة: يُقرأ من المصدر عند الحاجة ويُسلَّم للجلسة، ثم تُفرَّغ مكتبتها عند اختلاف المهمة
  var lastSel = null, rcache = {}, rorder = [];
  function normQ(t) { return String(t).replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').toLowerCase(); }
  var STOP = {}; 'ابحث اريد اكتب ملفاتي ملفي الملفات مكتبتي المكتبه هذا هذه عن على الي الذي التي ماذا كيف هل لماذا اين متى اعطني اذكر الويب ويب الرابط رابط هنا انت تحسن تعمل بكفاءه الان حلل لخص اشرح وضح ثم ايضا كل بعض طيب قلت قلته قولك كلامك ردك جوابك لما اذن يعني تقصد اقصد ذكرت اعلاه'.split(' ').forEach(function (w) { STOP[w] = 1; });
  function qTokens(t) { return normQ(t).split(/[^ء-غف-يa-z0-9]+/).map(function (w) { return w.replace(/^(وال|بال|لل|ال)/, ''); }).filter(function (w) { return w.length >= 3 && !STOP[w]; }); }
  function readLinked(p) {
    if (rcache[p]) return Promise.resolve(rcache[p]);
    var e = linked[p]; if (!e) return Promise.resolve(null);
    return Promise.resolve(e.file || e.fh.getFile()).then(function (f) { e.size = f.size; return window.NawaFiles.read(f); }).then(function (r) {
      if (r.content.length > 600000) r.content = r.content.slice(0, 600000);
      rcache[p] = r; rorder.push(p); if (rorder.length > 12) delete rcache[rorder.shift()]; return r;
    }, function () { return null; });
  }
  // نطاق البحث: ملفاتي (الربط)، ويكيبيديا العربية، مستودعات GitHub العامة. الأونلاين والأوفلاين مجموعتان منها لا زرّان منفصلان.
  var SRC = { files: true, wiki: true, github: true }; try { var sv = JSON.parse(ls('nawa.src') || 'null'); if (sv) SRC = sv; } catch (e) {}
  var repos = []; try { repos = JSON.parse(ls('nawa.repos') || '[]'); } catch (e) {}
  function saveSrc() { ls('nawa.src', JSON.stringify(SRC)); ls('nawa.repos', JSON.stringify(repos)); }
  var webUrl = {}, wcache = {}, treeCache = {}, webMeta = {}, quoteMode = false;
  function fnv(s) { var h = 2166136261; s = String(s); for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return ('00000000' + h.toString(16)).slice(-8); }
  var QUOTE_RE = /(اقتبس|اقتباس|نصا حرفي|نصًّا حرفيًّا|النص الحرفي|نص حرفي|حرفيا|حرفيًّا|انقل (لي )?(نص|الن))/;
  // الجلب بمهلة: مصدر معطّل لا يعلّق المحادثة
  function tfetch(u) { var c = new AbortController(), t = setTimeout(function () { c.abort(); }, 7000); return fetch(u, { signal: c.signal }).then(function (r) { clearTimeout(t); return r; }, function (e) { clearTimeout(t); throw e; }); }
  function jget(u) { return tfetch(u).then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); }); }
  function tget(u) { return tfetch(u).then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.text(); }); }
  function strip(h) { return String(h || '').replace(/<[^>]+>/g, '').replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&#0?39;/g, "'").replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim(); }
  function webDoc(out, nm, url, content) { nm = nm.replace(/#/g, '＃'); webUrl[nm] = url; out.push({ p: nm, r: { kind: 'text', content: content } }); }
  async function wikiDocsIn(lang, label, toks) {
    var q = toks.join(' '), k = 'w' + lang + ':' + q; if (wcache[k]) return wcache[k];
    var host = 'https://' + lang + '.wikipedia.org/w/api.php';
    var sr = await jget(host + '?action=query&list=search&srsearch=' + encodeURIComponent(q) + '&srlimit=3&format=json&origin=*');
    var ids = ((sr.query && sr.query.search) || []).map(function (x) { return x.pageid; }); if (!ids.length) return (wcache[k] = []);
    var ex = await jget(host + '?action=query&prop=extracts&exintro=1&explaintext=1&exlimit=3&pageids=' + ids.join('|') + '&format=json&origin=*'), out = [];
    ids.forEach(function (id) { var pg = ex.query.pages[id]; if (pg && pg.extract) webDoc(out, 'ويب/' + label + '/' + pg.title, 'https://' + lang + '.wikipedia.org/?curid=' + id, pg.title + '\n\n' + pg.extract); });
    return (wcache[k] = out);
  }
  // ويكيبيديا العربية، وتُضاف الإنجليزية إن كان في الطلب لاتينيّ أو لم تُسعف العربية
  async function wikiDocs(toks, raw) {
    var latin = /[a-z]{3,}/i.test(raw || ''), ar = [];
    try { ar = await wikiDocsIn('ar', 'ويكيبيديا', toks); } catch (e) {}
    if (latin || !ar.length) { try { return ar.concat(await wikiDocsIn('en', 'Wikipedia', toks)); } catch (e) {} }
    return ar;
  }
  // ويكي مصدر العربي (نصوص تراثية وكتب) وأرشيف الإنترنت (كتب ووثائق عامة): نتائج بحث بمقتطفاتها وروابطها
  async function archiveDocs(toks) {
    var q = toks.join(' '), k = 'a:' + q; if (wcache[k]) return wcache[k]; var out = [];
    var tasks = [
      jget('https://ar.wikisource.org/w/api.php?action=query&list=search&srsearch=' + encodeURIComponent(q) + '&srlimit=3&format=json&origin=*').then(function (r) {
        ((r.query && r.query.search) || []).forEach(function (x) { webDoc(out, 'ويب/ويكي مصدر/' + x.title, 'https://ar.wikisource.org/?curid=' + x.pageid, x.title + '\n\n' + strip(x.snippet)); });
      }),
      jget('https://archive.org/advancedsearch.php?q=' + encodeURIComponent(q) + '&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=description&rows=3&output=json').then(function (r) {
        (((r.response || {}).docs) || []).forEach(function (x) { var d = Array.isArray(x.description) ? x.description.join(' ') : (x.description || ''); webDoc(out, 'ويب/أرشيف الإنترنت/' + strip(x.title), 'https://archive.org/details/' + x.identifier, strip(x.title) + '\n\n' + strip(d)); });
      })
    ];
    await Promise.all(tasks.map(function (t) { return t.catch(function () {}); }));
    return (wcache[k] = out);
  }
  // مستودعات GitHub العامة، للطلبات التي تسأل عن مكتبة أو مستودع أو كود مفتوح
  async function repoSearchDocs(toks, raw) {
    if (!/github|مستودع|مكتب[ةه]|مفتوح|open ?source/i.test(raw || '')) return [];
    var q = toks.join(' '), k = 'g:' + q; if (wcache[k]) return wcache[k]; var out = [];
    var r = await jget('https://api.github.com/search/repositories?q=' + encodeURIComponent(q) + '&per_page=3');
    (r.items || []).forEach(function (x) { webDoc(out, 'ويب/GitHub/' + x.full_name, x.html_url, x.full_name + '\n\n' + (x.description || '') + '\n★ ' + x.stargazers_count); });
    return (wcache[k] = out);
  }
  async function githubDocs(toks) {
    var out = [];
    for (var i = 0; i < repos.length; i++) {
      var rp = repos[i];
      try {
        if (!treeCache[rp]) { var tr = await jget('https://api.github.com/repos/' + rp + '/git/trees/HEAD?recursive=1'); treeCache[rp] = (tr.tree || []).filter(function (x) { return x.type === 'blob' && supportedName(x.path) && (x.size || 0) < 400000; }).map(function (x) { return x.path; }); }
        var sc = treeCache[rp].map(function (pth) { var np = normQ(pth), sv = 0; toks.forEach(function (t) { if (np.indexOf(t) >= 0) sv += 1; }); return { pth: pth, s: sv }; }).filter(function (x) { return x.s > 0; }).sort(function (a, b) { return b.s - a.s; }).slice(0, 3);
        for (var j = 0; j < sc.length; j++) {
          var txt = await tget('https://raw.githubusercontent.com/' + rp + '/HEAD/' + sc[j].pth), nm = ('github/' + rp + '/' + sc[j].pth).replace(/#/g, '＃');
          webUrl[nm] = 'https://github.com/' + rp + '/blob/HEAD/' + sc[j].pth; out.push({ p: nm, r: { kind: 'text', content: txt.slice(0, 300000) } });
        }
      } catch (e) {}
    }
    return out;
  }
  // النطاق البحثي: يعيّنه المستخدم لمهمة بعينها؛ تعمل نواة داخله وحده، وتُهيّئه (تدرّب عليه) قبل الكتابة إن طُلب
  var scope = null, lastSources = [];
  var SCOPE_SET = /^\s*(نطاق\s+(عملك|عمليّاتك|عملياتك|البحث)[^:：]{0,30}[:：]|اعمل\s+(فقط\s+)?(في|داخل)\s+نطاق)\s*(.+)$/;
  var SCOPE_TRAIN = /(تدرّب|تدرب|تهيّأ|تهيأ|جهّز نفسك|جهز نفسك)[^]{0,12}(على|ل)\s*(هذا\s+)?النطاق/;
  var SCOPE_OFF = /(ألغِ|الغ|ألغي|أنهِ|انه)\s+(ال)?نطاق/;
  function scopeFiles() { var k = normQ(scope.text).split(/\s+/).filter(function (w) { return w.length >= 2 && !/^(مكتبه|المكتبه|ملفات|الملفات|مجلد|المجلد|في|من|هذه|هذا)$/.test(w); }); return Object.keys(linked).filter(function (pth) { var np = normQ(pth); return !k.length || k.every(function (w) { return np.indexOf(w) >= 0; }); }); }
  async function scopeCommand(t) {
    var m = t.match(SCOPE_SET);
    if (m) {
      var tx = m[m.length - 1].replace(/[.؟?]+$/, '').trim(), web = /ويكيبيديا|ويب|الانترنت|الإنترنت|github|جيت ?هاب/i.test(tx);
      scope = { text: tx, web: web, profile: null }; var n = web ? 0 : scopeFiles().length;
      return { 'عملية': 'تعيين', 'نص': tx, 'ويب': web, 'ملفات': n };
    }
    if (SCOPE_OFF.test(t)) { var had = !!scope; scope = null; lastSel = null; return had ? { 'عملية': 'إنهاء' } : { 'حالة': 'لا_نطاق' }; }
    if (SCOPE_TRAIN.test(t)) {
      if (!scope) return { 'حالة': 'لا_نطاق' };
      if (scope.web) return { 'حالة': 'نطاق_ويب' };
      var fs = scopeFiles(), t0 = Date.now(), freq = {}, docsN = 0, chars = 0;
      for (var i = 0; i < fs.length && Date.now() - t0 < 30000; i++) {
        var r = await readLinked(fs[i]); if (!r) continue; docsN++; chars += r.content.length;
        qTokens(r.content.slice(0, 200000)).forEach(function (w) { freq[w] = (freq[w] || 0) + 1; });
      }
      var top = Object.keys(freq).sort(function (a, b) { return freq[b] - freq[a]; }).slice(0, 15);
      scope.profile = { docs: docsN, of: fs.length, chars: chars, top: top, at: new Date().toISOString().slice(0, 16).replace('T', ' ') };
      return { 'عملية': 'تهيئة', 'قُرئت': docsN, 'من': fs.length, 'أحرف': chars, 'أبرز': top };
    }
    return null;
  }
  var WEB_NIAT = { 'بحث_معرفة': 1, 'شرح_مفهوم': 1, 'تحويل_صياغة': 0 };
  async function prepareLinked(q, nia) {
    lastSources = [];
    quoteMode = QUOTE_RE.test(q);
    var scp = scope, scpWeb = !scp || scp.web;
    var paths = Object.keys(linked), online = navigator.onLine !== false && (SRC.wiki || SRC.archive !== false || (SRC.github && repos.length));
    if (!paths.length && !online) return;
    var toks = qTokens(q).filter(function (t) { return !/^(اقتبس|اقتباس|حرفي|حرفيا|انقل|نص|لي|كتب|ما)$/.test(t); }), sel = [], social = /^(السلام|مرحبا|اهلا|شكرا|من انت|ما انت|عرف)|(هل (انت|تستطيع|تقدر|تعمل)|ماذا (تحسن|تستطيع|تفعل|تجيد)|تعمل بكفاءه|كيف حالك)/.test(normQ(q).trim());
    if (online && scpWeb && toks.length && !social && (!nia || WEB_NIAT[nia])) {
      var got = await Promise.all([SRC.wiki ? wikiDocs(toks, q).catch(function () { return []; }) : [], SRC.archive !== false ? archiveDocs(toks).catch(function () { return []; }) : [], SRC.archive !== false ? repoSearchDocs(toks, q).catch(function () { return []; }) : [], SRC.github ? githubDocs(toks) : []]);
      // بوابة الصلة: لا يدخل مصدرٌ لا يغطي معظم جذور الطلب؛ ويُوثَّق كل مصدر مقبول (رابط، وقت الجلب، بصمة، ما غطّاه)
      var need = toks.length >= 2 ? Math.max(2, Math.ceil(toks.length * 0.6)) : 1;
      got.forEach(function (g) {
        g.forEach(function (d) {
          var low = normQ(d.r.content), cov = toks.filter(function (t) { return low.indexOf(t) >= 0; });
          if (cov.length < need) return;
          webMeta[d.p] = { at: new Date().toISOString().slice(0, 16).replace('T', ' '), hash: fnv(d.r.content), covered: cov, size: d.r.content.length };
          sel.push({ p: d.p, r: d.r, s: 1 });
        });
      });
    }
    if (scp && !scp.web) paths = scopeFiles();
    if (SRC.files && paths.length && toks.length && !social && !(scp && scp.web)) {
      var sc = paths.map(function (p) { var np = normQ(p), s = 0; toks.forEach(function (t) { if (np.indexOf(t) >= 0) s += 5; }); return { p: p, s: s }; }).sort(function (a, b) { return b.s - a.s; });
      var t0 = Date.now(), n = 0;
      for (var i = 0; i < sc.length && n < (scp ? 150 : 40) && Date.now() - t0 < (scp ? 15000 : 6000); i++) {
        var it = sc[i], r = await readLinked(it.p); n++; if (!r) continue;
        var low = normQ(r.content), hits = 0;
        toks.forEach(function (t) { var k = low.indexOf(t); while (k >= 0 && hits < 200) { hits++; k = low.indexOf(t, k + t.length); } });
        it.s += hits; it.r = r;
      }
      sel = sel.concat(sc.filter(function (x) { return x.s > 0 && x.r; }).slice(0, 5));
    }
    lastSources = sel.slice(0, 4).map(function (x) { return { name: x.p.replace(/^ويب\//, ''), url: webUrl[x.p] || '', text: String(x.r.content || '').slice(0, 1500) }; });
    var key = sel.map(function (x) { return x.p; }).join('|');
    if (key === lastSel) return;
    lastSel = key; await call('صفّر_المكتبة');
    for (var j = 0; j < sel.length; j++) await sendDoc(sel[j].p, sel[j].r, 'link');
  }
  function ingest(file, quiet, mode) {
    var name = (file.webkitRelativePath || file.name).replace(/#/g, '＃'), k = mode + ':' + name;
    if (!window.NawaFiles.supported[window.NawaFiles.ext(file.name)] && quiet) return;
    if (mode === 'link') {
      if (!supportedName(file.name)) { docs[k] = { name: name, mode: mode, state: 'bad', size: file.size, note: 'صيغة غير مدعومة بعد' }; renderDocs(); return; }
      addLinked(name, file.size, { file: file }); syncLinked(); renderDocs(); return;
    }
    docs[k] = { name: name, mode: mode, state: 'busy', size: file.size }; renderDocs();
    queue = queue.then(function () {
      return window.NawaFiles.read(file).then(function (r) {
        if (mode === 'attach' && r && typeof r.content === 'string') attached[name] = r.content.slice(0, 600000);
        return sendDoc(name, r, mode);
      }).then(function (res) { docs[k] = { name: name, mode: mode, state: 'ok', chunks: res['مقاطع'], size: file.size }; },
        function (err) {
          var m = String(err && err.message);
          docs[k] = { name: name, mode: mode, state: 'bad', size: file.size, note: m === 'unsupported' ? (/^image\//.test(file.type) ? 'قراءة الصور غير متاحة بعد' : 'صيغة غير مدعومة بعد') : m === 'large' ? 'الملف أكبر من الحد' : 'تعذّرت القراءة' };
        }).then(renderDocs);
    });
  }
  function removeDoc(k) {
    var d = docs[k]; if (!d) return;
    if (d.mode === 'attach') delete attached[d.name];
    delete docs[k]; renderDocs();
    if (d.mode === 'link') { delete linked[d.name]; delete rcache[d.name]; syncLinked(); return; }
    queue = queue.then(function () { return call('إزالة_مرفق', d.name).catch(function () {}); });
  }
  function clearAttached() {
    Object.keys(docs).forEach(function (k) { if (docs[k].mode === 'attach') delete docs[k]; });
    renderDocs(); queue = queue.then(function () { return call('صفّر_المرفقات').catch(function () {}); });
  }
  function kb(n) { return n > 1048576 ? (n / 1048576).toFixed(1) + ' م.ب' : Math.max(1, Math.round(n / 1024)) + ' ك.ب'; }
  function renderDocs() {
    var names = Object.keys(docs), box = $('#files'); box.innerHTML = '';
    var shown = 0, more = 0;
    names.forEach(function (n) {
      if (docs[n].mode === 'link' && docs[n].state === 'ok' && ++shown > 30) { more++; return; }
      var d = docs[n], r = el('div', 'fr'), t = el('div', 't'), b = el('b', '', d.name), s = el('span', d.state === 'bad' ? 'bad' : '', d.state === 'busy' ? 'تُفهرَس الآن…' : d.state === 'ok' ? (d.mode === 'attach' ? kb(d.size) + ' · ' + d.chunks + ' مقطعًا · مرفق' : (d.size ? kb(d.size) + ' · ' : '') + 'مربوط، يُقرأ عند الحاجة') : d.note);
      t.appendChild(b); t.appendChild(s); r.appendChild(t);
        // إضافة عنوان المحادثة إذا لم يكن موجودًا
        if (!document.querySelector('.conversation-header')) {
          var header = el('div', 'conversation-header');
          var title = el('span', 'conversation-title', 'عنوان المحادثة');
          var renameBtn = el('button', 'rename', 'إعادة تسمية');
          var starBtn = el('button', 'star', 'نجمة');
          var deleteBtn = el('button', 'delete', 'حذف');
          header.appendChild(title);
          header.appendChild(renameBtn);
          header.appendChild(starBtn);
          header.appendChild(deleteBtn);
          document.body.insertBefore(header, document.body.firstChild);
        }
      if (d.grant) { var gb = el('button', '', 'منح الوصول'); gb.onclick = function () { d.grant(); }; r.appendChild(gb); }
      var x = el('button', '', '×'); x.title = 'إزالة'; x.onclick = function () { removeDoc(n); }; r.appendChild(x);
        // زر مشاركة لقطة الشاشة
        var shareBtn = el('button', 'share', 'مشاركة');
        shareBtn.onclick = function () { shareSnapshot(n); };
        r.appendChild(shareBtn);
        box.appendChild(r);
    });
    if (more) { var mr = el('div', 'fr'), mt = el('div', 't'); mt.appendChild(el('span', '', 'و' + more + ' ملفًا مربوطًا آخر')); mr.appendChild(mt); box.appendChild(mr); }
    var a = $('#attached'); a.innerHTML = '';
    names.forEach(function (n) { var d = docs[n]; if (d.mode === 'attach' && d.state === 'bad') { var c = el('span', 'att badc'), nm = el('b', '', d.name.length > 22 ? d.name.slice(0, 20) + '…' : d.name), x = el('button', 'x', '×'); c.title = d.note || ''; x.onclick = function (e) { e.stopPropagation(); removeDoc(n); }; c.appendChild(nm); c.appendChild(el('em', '', d.note || '')); c.appendChild(x); a.appendChild(c); } });
    var ok = names.filter(function (n) { return docs[n].state !== 'bad'; }), linked = 0, linkBusy = false;
    ok.forEach(function (n) {
      var d = docs[n];
      if (d.mode === 'attach') {
        var c = el('span', 'att' + (d.state === 'busy' ? ' busy' : '')), nm = el('b', '', d.name.length > 26 ? d.name.slice(0, 24) + '…' : d.name), x = el('button', 'x', '×');
        c.title = d.name; x.title = 'إزالة'; x.onclick = function (e) { e.stopPropagation(); removeDoc(n); };
        c.appendChild(nm); c.appendChild(x); c.onclick = openConn; a.appendChild(c);
      } else { linked++; if (d.state === 'busy') linkBusy = true; }
    });
    if (linked) { var s = el('span', 'att' + (linkBusy ? ' busy' : '')); s.innerHTML = 'المكتبة <b></b> ملف'; s.querySelector('b').textContent = linked; s.onclick = openConn; a.appendChild(s); }
  }
  function take(list, quiet, mode) { [].slice.call(list).forEach(function (f) { ingest(f, quiet, mode); }); }

  // ===== أدوات عرض =====
  var IC = {
    copy: '<svg viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>',
    up: '<svg viewBox="0 0 24 24"><path d="M7 11v9H4v-9zM7 11l4-8a2 2 0 0 1 2 2v4h6a2 2 0 0 1 2 2l-1.5 7a2 2 0 0 1-2 1.6H7"/></svg>',
    down: '<svg viewBox="0 0 24 24"><path d="M7 13V4H4v9zM7 13l4 8a2 2 0 0 0 2-2v-4h6a2 2 0 0 0 2-2l-1.5-7A2 2 0 0 0 17.5 4H7"/></svg>',
    save: '<svg viewBox="0 0 24 24"><path d="M12 4v11m0 0l-4-4m4 4l4-4M5 19h14"/></svg>',
    path: '<svg viewBox="0 0 24 24"><circle cx="6" cy="6" r="2"/><circle cx="18" cy="12" r="2"/><circle cx="6" cy="18" r="2"/><path d="M8 6h5a3 3 0 0 1 3 3v1M8 18h5a3 3 0 0 0 3-3v-1"/></svg>',
    edit: '<svg viewBox="0 0 24 24"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/></svg>',
    down2: '<svg viewBox="0 0 24 24"><path d="M12 5v14m0 0l-6-6m6 6l6-6"/></svg>',
    menu: '<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
    stop: '<svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/></svg>',
    retry: '<svg viewBox="0 0 24 24"><path d="M20 12a8 8 0 1 1-2.6-5.9M20 4v5h-5"/></svg>',
    gear: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M12 3v2m0 14v2M3 12h2m14 0h2M5.6 5.6 7 7m10 10 1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/></svg>',
    ghost: '<svg viewBox="0 0 24 24"><path d="M5 21V11a7 7 0 0 1 14 0v10l-3-2-2 2-2-2-2 2-2-2z"/><circle cx="9.5" cy="11" r=".8" fill="currentColor"/><circle cx="14.5" cy="11" r=".8" fill="currentColor"/></svg>'
  };
  function ibtn(icon, label, cls) { var b = el('button', cls || ''); b.type = 'button'; b.innerHTML = icon + (label ? '<span></span>' : ''); if (label) b.lastChild.textContent = label; b.title = label || ''; return b; }
  function flash(b, txt) { var sp = b.querySelector('span'); if (!sp) return; var o = sp.textContent; sp.textContent = txt; setTimeout(function () { sp.textContent = o; }, 1300); }
  function copyText(t) { try { return navigator.clipboard.writeText(t); } catch (e) { return Promise.reject(e); } }
  // نص بسيط منسَّق: قوائم «- » و«• »، **غامق**، `شيفرة`، وأسوار ```
  function inline(parent, txt) {
    var re = /(\*\*[^*\n]+\*\*|__[^_\n]+__|`[^`\n]+`|\[[^\]\n]+\]\(https?:\/\/[^\s)]+\)|\*[^*\s][^*\n]*\*|(?:^|[\s(])_[^_\s][^_\n]*_)/g, last = 0, m;
    while ((m = re.exec(txt))) {
      var tok = m[0], lead = '';
      if (/^[\s(]/.test(tok)) { lead = tok.charAt(0); tok = tok.slice(1); }
      if (m.index + (lead ? 0 : 0) > last) parent.appendChild(document.createTextNode(txt.slice(last, m.index)));
      if (lead) parent.appendChild(document.createTextNode(lead));
      if (tok.slice(0, 2) === '**' || tok.slice(0, 2) === '__') parent.appendChild(el('b', '', tok.slice(2, -2)));
      else if (tok.charAt(0) === '`') parent.appendChild(el('code', '', tok.slice(1, -1)));
      else if (tok.charAt(0) === '[') { var lm = /^\[([^\]]+)\]\((.+)\)$/.exec(tok), a = el('a', '', lm[1]); a.href = lm[2]; a.target = '_blank'; a.rel = 'noopener noreferrer'; parent.appendChild(a); }
      else parent.appendChild(el('i', '', tok.slice(1, -1)));
      last = m.index + m[0].length;
    }
    if (last < txt.length) parent.appendChild(document.createTextNode(txt.slice(last)));
  }
  function tableCells(ln) { return ln.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(function (c) { return c.trim(); }); }
  function rich(text) {
    var box = el('div'), lines = String(text || '').split('\n'), i = 0, list = null, olist = null, para = [];
    function flushPara() { if (para.length) { var p = el('p'); inline(p, para.join('\n')); box.appendChild(p); para = []; } }
    function endLists() { list = null; olist = null; }
    while (i < lines.length) {
      var ln = lines[i], m;
      if (/^```/.test(ln)) {
        flushPara(); endLists(); var code = []; i++;
        while (i < lines.length && !/^```/.test(lines[i])) { code.push(lines[i]); i++; }
        i++; box.appendChild(codeBlock(code.join('\n'), null, true)); continue;
      }
      if ((m = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/.exec(ln))) { flushPara(); endLists(); var h = el('h' + Math.min(6, m[1].length + 1), 'mh'); inline(h, m[2]); box.appendChild(h); i++; continue; }
      if (/^\s{0,3}([-*_])(\s*\1){2,}\s*$/.test(ln)) { flushPara(); endLists(); box.appendChild(el('hr')); i++; continue; }
      if (/^\s*\|.*\|\s*$/.test(ln) && i + 1 < lines.length && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(lines[i + 1])) {
        flushPara(); endLists();
        var head = tableCells(ln), tb = el('table'), th = el('thead'), tr0 = el('tr'), tbd = el('tbody'); i += 2;
        head.forEach(function (c) { var x = el('th'); inline(x, c); tr0.appendChild(x); }); th.appendChild(tr0); tb.appendChild(th);
        while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) { var tr = el('tr'); tableCells(lines[i]).forEach(function (c) { var x = el('td'); inline(x, c); tr.appendChild(x); }); tbd.appendChild(tr); i++; }
        tb.appendChild(tbd); var wrap = el('div', 'tbl'); wrap.appendChild(tb); box.appendChild(wrap); continue;
      }
      if ((m = /^\s*>\s?(.*)$/.exec(ln))) { flushPara(); endLists(); var q = []; while (i < lines.length && (m = /^\s*>\s?(.*)$/.exec(lines[i]))) { q.push(m[1]); i++; } var bq = el('blockquote'), bp = el('p'); inline(bp, q.join('\n')); bq.appendChild(bp); box.appendChild(bq); continue; }
      if ((m = /^(\s*)(?:[-•*+])\s+(.*)$/.exec(ln))) {
        flushPara(); olist = null;
        if (!list) { list = el('ul'); box.appendChild(list); }
        var li = el('li'); if (m[1].length >= 2) li.className = 'sub'; inline(li, m[2]); list.appendChild(li);
      } else if ((m = /^(\s*)(\d{1,3})[.)]\s+(.*)$/.exec(ln))) {
        flushPara(); list = null;
        if (!olist) { olist = el('ol'); olist.start = +m[2]; box.appendChild(olist); }
        var oi = el('li'); if (m[1].length >= 2) oi.className = 'sub'; inline(oi, m[3]); olist.appendChild(oi);
      } else if (ln.trim() === '') { flushPara(); endLists(); }
      else { endLists(); para.push(ln); }
      i++;
    }
    flushPara(); return box;
  }

  // ===== المحادثة =====
  var sendIc = $('#send').innerHTML, curPending = null, reqId = 0, tempMode = false;
  var inp = $('#in'), send = $('#send'), col = $('#col'), scroll = $('#scroll'), hist = $('#hist'), hero = $('#hero'), busyAsk = false;
  var convs = [], curConv = null;
  try { convs = JSON.parse(ls('nawa.convs') || '[]'); } catch (e) { convs = []; }
  function saveConvs() { try { ls('nawa.convs', JSON.stringify(convs.filter(function (c) { return !c.temp; }).slice(0, 30))); } catch (e) {} }
  function grow() { inp.style.height = 'auto'; inp.style.height = Math.min(inp.scrollHeight, 200) + 'px'; send.disabled = !busyAsk && !inp.value.trim(); if (send.classList.contains('stop') !== busyAsk) { send.classList.toggle('stop', busyAsk); send.innerHTML = busyAsk ? IC.stop : sendIc; send.setAttribute('aria-label', busyAsk ? 'إيقاف' : 'إرسال'); } }
  inp.addEventListener('input', grow);
  inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); go(); } });
  send.onclick = function () { if (busyAsk) stopAsk(); else go(); };
  document.querySelectorAll('.chip').forEach(function (c) { c.onclick = function () { inp.value = c.dataset.q || c.textContent; grow(); inp.focus(); }; });

  var editIdx = null;
  function msg(role, node, idx) {
    var d = el('div', 'msg ' + (role === 'u' ? 'u' : 'a')), av = el('div', 'av', role === 'u' ? 'أ' : 'ن'), tx = el('div', 'tx');
    if (idx !== undefined) d.dataset.i = idx;
    if (typeof node === 'string') tx.textContent = node; else tx.appendChild(node);
    d.appendChild(av); d.appendChild(tx);
    if (role === 'u' && idx !== undefined) {
      var eb = ibtn(IC.edit, '', 'medit'); eb.title = 'تعديل الرسالة'; eb.setAttribute('aria-label', 'تعديل الرسالة');
      eb.onclick = function () { startEdit(idx, tx.textContent); }; d.appendChild(eb);
      var cb = ibtn(IC.copy, '', 'mcopy'); cb.title = 'نسخ الرسالة'; cb.setAttribute('aria-label', 'نسخ الرسالة');
      cb.onclick = function () { navigator.clipboard.writeText(tx.textContent); }; d.appendChild(cb);
    }
    if (PX.msgx) PX.msgx(d, role, idx, tx);
    col.appendChild(d); scroll.scrollTop = scroll.scrollHeight; return d;
  }
  function startEdit(idx, text) { if (PX.edit && PX.edit(idx, text)) return; editIdx = idx; inp.value = text; inp.placeholder = 'عدّل رسالتك ثم أرسلها'; grow(); inp.focus(); }
  function cancelEdit() { editIdx = null; inp.placeholder = 'اكتب طلبك هنا'; }
  // اقتراحات الانطلاق: تملأ مربع الكتابة ببداية طلب وتترك الإرسال للمستخدم (لا ردود جاهزة)
  if ($('#chips')) $('#chips').addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('[data-fill]'); if (!b) return; inp.value = b.getAttribute('data-fill'); grow(); inp.focus(); try { inp.setSelectionRange(inp.value.length, inp.value.length); } catch (x) {} });
  function thinking() { var d = el('div', 'dots'); d.setAttribute('role', 'status'); d.setAttribute('aria-label', 'يفكّر'); d.innerHTML = '<i></i><i></i><i></i>'; return d; }
  function hideHero() { if (hero) { hero.remove(); hero = null; if ($('#chips')) $('#chips').style.display = 'none'; } }
  function urlFor(id) {
    var p = String(id).split('/');
    if (p[0] === 'lesson') return '/learn/' + p[1] + '/';
    if (p[0] === 'explain') return '/explain/' + p[1] + '/';
    if (p[0] === 'example') return '/examples/#' + p[1];
    if (p[0] === 'dict') return '/dictionary/';
    return null;
  }
  function codeBlock(code, source, plain) {
    var w = el('div', 'cb'), bar = el('div', 'bar'), pre = el('pre'), out = el('div', 'out');
    var v = el('span', plain ? '' : 'v', plain ? 'شيفرة' : '✓ جُرِّب فأعاد الناتج المتوقع'); bar.appendChild(v); bar.appendChild(el('span', 'sp'));
    var run = el('button', '', 'شغّل'), cp = el('button', '', 'نسخ'), ed = el('a', '', 'افتح في المحرر');
    ed.href = '/editor/?code=' + encodeURIComponent(code); ed.target = '_blank'; ed.rel = 'noopener';
    run.onclick = function () { call('شغّل', code).then(function (r) { out.className = 'out' + (r.ok ? '' : ' err'); out.textContent = r.out.join('\n') + (r.ok ? '' : (r.out.length ? '\n' : '') + '✗ ' + r.error); out.style.display = 'block'; }); };
    cp.onclick = function () { try { navigator.clipboard.writeText(code); cp.textContent = 'نُسخ'; setTimeout(function () { cp.textContent = 'نسخ'; }, 1200); } catch (e) {} };
    bar.appendChild(run); bar.appendChild(cp); bar.appendChild(ed);
    pre.textContent = code; if (plain && !/[\u0600-\u06FF]/.test(code)) pre.className = 'ltr'; out.style.display = 'none'; w.appendChild(bar); w.appendChild(pre); w.appendChild(out); return w;
  }
  // حالات النظام: رموز تُعرض إشعارًا تشغيليًّا صغيرًا لا كلامًا منسوبًا إلى نواة؛ لا تُحفظ في سجلّ المحادثة ولا تُغذّى للنموذج ولا تُسجَّل ردًّا
  var QTYPE = { 'رقم': 'أكمل بالرقم', 'إكمال': 'أكمل بالكلمة', 'صح_خطأ': 'صح أم خطأ', 'صياغة_أمينة': 'الصياغة الواردة' };
  var TRAP = { 'أرقام_متقاربة': 'رقم متقارب', 'كلمة_من_سياق_آخر': 'كلمة من سياق آخر', 'جملة_غير_مألوفة': 'جملة غير مألوفة', 'تبديل_كلمة': 'تبديل كلمة', 'صياغات_متقاربة': 'صياغات متقاربة' };
  function qType(k) { return QTYPE[k] || k; }
  function reason(r) {
    switch (r['نوع']) {
      case 'رقم_من_جملة_أخرى': case 'كلمة_من_جملة_أخرى': return '«' + r['جملة'] + '»';
      case 'رقم_قريب': return '≈';
      case 'صياغة_معدلة': return r['من'] + ' ← ' + r['إلى'];
      case 'جملة_معدلة': return r['من'] + ' ← ' + r['إلى'] + ' · «' + r['الأصل'] + '»';
      default: return '';
    }
  }
  var NOTE = { 'لا_مرفق': 'لا ملف مرفق', 'لا_نتائج': 'لا نتائج', 'لا_نص': 'لا نص في الطلب', 'لا_مصادر': 'لا مصادر مربوطة', 'لا_تصحيح': 'لا تصحيحات', 'محرك_غير_متاح': 'المحرك غير متاح', 'اقتباس_قصير': 'الاقتباس قصير', 'لا_اقتباس': 'لا اقتباس في الطلب', 'لا_شرح_سابق': 'لا شرح سابق', 'لا_شيفرة_سابقة': 'لا شيفرة سابقة', 'تعذر_بناء_أسئلة': 'تعذّر بناء أسئلة من النص', 'لا_برنامج_مطابق': 'لا برنامج موثَّق مطابق', 'نموذج_غير_مفعّل': 'نموذج التوليد غير مفعّل', 'لا_webgpu': 'WebGPU غير متاح في هذا المتصفح', 'فشل_التوليد': 'تعذّر إكمال الرد', 'فشل_الطلب': 'فشل الطلب', 'مقابلة_ناقصة': 'تلزم نسختان للمقابلة', 'نص_طويل': 'النص فوق حدّ المقابلة', 'لا_فروق': 'لا فروق بين النسختين', 'لا_كلمة': 'لا كلمة في الطلب', 'لا_تحليل': 'لا تحليل لهذه الكلمة', 'لا_تشكيل': 'الكلمة غير مشكولة', 'لا_نطاق': 'لا نطاق مُعيَّن', 'نطاق_ويب': 'نطاق الويب يُجلب وقت السؤال', 'لا_ملفات_مربوطة': 'لا ملفات مربوطة', 'نطاق_منتهٍ': 'انتهى النطاق', 'سليمة': 'الشيفرة سليمة', 'تعذّر': 'تعذّر الإصلاح', 'تشخيص': 'تشخيص بلا إصلاح', 'لا_ما_يتابع': 'لا ما يُتابَع', 'لم_تتحقق': 'لم تتحقق الخطوة', 'لا_ناتج': 'لا ناتج', 'سقف_الخطوات': 'بلغت الخطة سقف الخطوات' };
  function noteEl(code) { var d = el('div', 'note', NOTE[code] || 'لا نتائج'); d.dataset.code = code; return d; }

  // عارض النتائج المنظمة: المحركات تُرجع بيانات، والمفردات هنا أسماء حقول ورموز لا جمل
  var FIX = { 'كلمات_إنجليزية': 'كلمات إنجليزية ← عربية', 'فواصل_لاتينية': 'فواصل لاتينية ← عربية', 'فاصلة_ختامية': 'فاصلة ختامية محذوفة', 'نصوص_مفتوحة': 'نص أُغلق', 'توازن_الأقواس': 'أقواس موازَنة', 'اسم_مبدَّل': 'اسم مبدَّل' };
  var KEYS = { 'أعلام': 'الأعلام', 'أماكن': 'الأماكن', 'كتب': 'الكتب', 'آيات': 'الآيات' };
  var LETTERS = ['أ', 'ب', 'ج', 'د'];
  function ar(x) { return String(x).replace(/\d/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[d]; }); }
  function pct(x) { return ar(Math.floor(Number(x) * 100)) + '٪'; }
  function kv(box, label, value) { var d = el('div', 'kv'); d.appendChild(el('b', '', label)); d.appendChild(el('span', '', ar(value))); box.appendChild(d); }
  function outEl(lines, ok) { var w = el('div', 'cb'), o = el('div', 'out' + (ok === false ? ' err' : '')); o.textContent = lines.join('\n'); w.appendChild(o); return w; }
  function diagEl(dg) {
    var d = el('div', 'diag'); d.appendChild(el('p', '', dg['تفسير']));
    if (dg['نص_السطر']) d.appendChild(el('code', '', 'السطر ' + dg['سطر'] + ': ' + dg['نص_السطر']));
    d.appendChild(el('p', '', dg['اقتراح'])); return d;
  }
  function listEl(items) { var u = el('ul', 'rl'); items.forEach(function (t) { u.appendChild(el('li', '', t)); }); return u; }
  function explainEl(sh) {
    var d = el('div', 'xp');
    (sh['أسطر'] || []).forEach(function (r) { var row = el('div', 'xr'); row.style.paddingInlineStart = (r['عمق'] * 16) + 'px'; if (r['مصدر']) row.appendChild(el('code', '', String(r['مصدر']).trim())); row.appendChild(el('span', '', r['شرح'])); d.appendChild(row); });
    if (sh['ناتج'] && sh['ناتج'].length) d.appendChild(outEl(sh['ناتج'].map(String)));
    return d;
  }
  // يضيف كتل البيانات المنظمة إلى الصندوق ويعيد هل أضاف شيئًا
  function dataBlocks(r, n, box) {
    var any = false;
    var fx = n['إصلاح'];
    if (fx) {
      any = true;
      if (fx['إصلاحات'] && fx['إصلاحات'].length) box.appendChild(listEl(fx['إصلاحات'].map(function (f) { return f['نوع'] === 'اسم_مبدَّل' ? FIX[f['نوع']] + ': ' + f['من'] + ' ← ' + f['إلى'] : FIX[f['نوع']] + ' (' + ar(f['عدد']) + ')'; })));
      if (fx['حالة'] === 'أُصلحت') box.appendChild(codeBlock(fx['شيفرة'], 'بعد الإصلاح')); else box.appendChild(noteEl(fx['حالة']));
      if (fx['تشخيص']) box.appendChild(diagEl(fx['تشخيص']));
      if (fx['ناتج'] && fx['ناتج'].length && (fx['حالة'] === 'سليمة' || fx['حالة'] === 'أُصلحت')) box.appendChild(outEl(fx['ناتج'].map(String)));
    }
    var nq = n['نطاق'];
    if (nq) {
      any = true; var nd = el('div', 'pas');
      if (nq['عملية'] === 'تعيين') { kv(nd, 'النطاق', nq['نص']); kv(nd, 'المصدر', nq['ويب'] ? 'الويب' : 'ملفات مربوطة'); if (!nq['ويب']) { if (nq['ملفات']) kv(nd, 'ملفات', nq['ملفات']); else nd.appendChild(noteEl('لا_ملفات_مربوطة')); } }
      else if (nq['عملية'] === 'تهيئة') { kv(nd, 'قُرئت', nq['قُرئت'] + ' / ' + nq['من']); kv(nd, 'أحرف', nq['أحرف']); kv(nd, 'أبرز', nq['أبرز'].join('، ')); }
      else nd.appendChild(noteEl('نطاق_منتهٍ'));
      box.appendChild(nd);
    }
    var fqh = n['فقه'];
    if (fqh && fqh.length) { any = true; fqh.forEach(function (q) { var d = el('div', 'pas'); d.appendChild(el('b', '', '«' + q['نص'] + '»')); d.appendChild(el('span', 'srcline', q['كتاب'] + '، ج' + ar(q['جزء']) + ' ص' + ar(q['صفحة']))); box.appendChild(d); }); }
    var mq = n['مقابلة'];
    if (mq) {
      any = true;
      if (mq['حواش']) { var pre = el('pre', 'app'); pre.textContent = mq['حواش']; box.appendChild(pre); }
      var ks = Object.keys(mq['ملخص'] || {}); if (ks.length) { var row = el('div', 'fr'); ks.sort().forEach(function (k) { row.appendChild(el('span', 'chip', k + ' ' + ar(mq['ملخص'][k]))); }); box.appendChild(row); }
    }
    var sr = n['صرف'];
    if (sr && sr.length) {
      any = true;
      sr.forEach(function (t) {
        var d = el('div', 'pas'); d.appendChild(el('b', '', t['وزن'] === 'مبني' ? t['نوع'] : t['جذر']));
        if (t['وزن'] !== 'مبني') d.appendChild(el('span', '', t['وزن'] + (t['بادئة'] || t['لاحقة'] ? ' · ' + [t['بادئة'], t['جذع'], t['لاحقة']].filter(Boolean).join('+') : '') + ' · ' + pct(t['ثقة'])));
        box.appendChild(d);
      });
    }
    var sd = n['صرف_ذري'];
    if (sd && sd.length) {
      any = true;
      sd.forEach(function (w) {
        var d = el('div', 'pas'); d.appendChild(el('b', '', '«' + w['كلمة'] + '»'));
        if (!w['تحليلات'].length) d.appendChild(noteEl(w['مشكولة'] ? 'لا_تحليل' : 'لا_تشكيل'));
        w['تحليلات'].forEach(function (a) { var r = el('div', 'kvs'); a['حقول'].forEach(function (f) { kv(r, f[0], f[1]); }); d.appendChild(r); });
        box.appendChild(d);
      });
    }
    var ml = n['إملاء'];
    if (ml && ml['اقتراحات'] && ml['اقتراحات'].length) {
      any = true;
      box.appendChild(listEl(ml['اقتراحات'].map(function (f) { return '«' + f['أصل'] + '» ← «' + f['اقتراح'] + '» (' + f['قاعدة'] + ')' + (f['غامض'] ? ' · غير مطبَّق: ' + f['شرح'] : ''); })));
      if (ml['مصحَّح']) { var cb = el('div', 'cb'), pr = el('pre'); pr.textContent = ml['مصحَّح']; cb.appendChild(pr); box.appendChild(cb); }
    }
    var tk = n['تخريج'];
    if (tk && tk['نتائج'] && tk['نتائج'].length) {
      any = true;
      tk['نتائج'].forEach(function (m) { var d = el('div', 'pas'); d.appendChild(el('b', '', m['معرف'])); d.appendChild(el('span', '', pct(m['تطابق']) + ' · ' + String(m['نص']).slice(0, 240))); box.appendChild(d); });
    }
    var ks2 = n['كشاف'];
    if (ks2) {
      Object.keys(KEYS).forEach(function (k) { if (ks2[k] && ks2[k].length) { any = true; box.appendChild(el('h4', '', KEYS[k])); box.appendChild(listEl(ks2[k])); } });
    }
    var au = n['تأليف'];
    if (au) { any = true; box.appendChild(codeBlock(au['شيفرة'], 'مؤلَّف')); if (au['ناتج'] && au['ناتج'].length) box.appendChild(outEl(au['ناتج'].map(String))); }
    var tl = n['تعليم'];
    if (tl) { any = true; box.appendChild(el('p', '', tl['وصف'])); if (tl['شيفرة']) box.appendChild(codeBlock(tl['شيفرة'], 'مثال')); }
    if (n['شرح'] && (n['شرح']['أسطر'] || n['شرح']['خطأ'])) { any = true; if (n['شرح']['صحيح'] === false) box.appendChild(el('code', '', n['شرح']['خطأ'])); else box.appendChild(explainEl(n['شرح'])); }
    var qz = n['اختبار'];
    if (qz && qz.length) {
      any = true;
      qz.forEach(function (q, i) { var d = el('div', 'pas'); d.appendChild(el('b', '', ar(i + 1) + ') ' + qType(q['نوع']) + (q['سؤال'] ? ' ' + '«' + q['سؤال'] + '»' : ''))); q['خيارات'].forEach(function (c, k) { d.appendChild(el('span', '', LETTERS[k] + ') ' + c)); }); box.appendChild(d); });
    }
    var qa = n['أسئلة_وأجوبة'];
    if (qa && qa.length) {
      any = true;
      qa.forEach(function (q) { var d = el('div', 'pas'); d.appendChild(el('b', '', q['سؤال'])); d.appendChild(el('span', '', q['خيارات'][q['صحيح']])); d.appendChild(el('span', 'srcline', '«' + q['مصدر'] + '»')); box.appendChild(d); });
    }
    var sc = n['تصحيح'];
    if (sc) {
      any = true; box.appendChild(el('h4', '', ar(sc['درجة']) + ' / ' + ar(sc['من'])));
      (sc['بنود'] || []).forEach(function (b, i) {
        var d = el('div', 'pas'); d.appendChild(el('b', '', ar(i + 1) + ') ' + (b['صحيحة'] ? '✓ ' : '✗ ') + qType(b['نوع']) + (b['سؤال'] ? ' «' + b['سؤال'] + '»' : '')));
        if (!b['صحيحة']) { d.appendChild(el('span', '', (b['اختيار'] >= 0 ? 'المختار: ' + LETTERS[b['اختيار']] + ') ' + b['خيارات'][b['اختيار']] + ' · ' : '') + 'الصحيح: ' + LETTERS[b['الصحيح']] + ') ' + b['خيارات'][b['الصحيح']])); var rs = b['أسباب'] && b['أسباب'][b['اختيار']]; d.appendChild(el('span', 'chip', TRAP[b['فخ']] || b['فخ'])); if (rs) d.appendChild(el('span', '', reason(rs))); }
        d.appendChild(el('span', 'srcline', '«' + b['مصدر'] + '»')); box.appendChild(d);
      });
    }
    var sm2 = n['ملخص'];
    if (sm2) { any = true; if (r['نوع'] === 'نقاط' && sm2['جمل']) box.appendChild(listEl(sm2['جمل'].map(function (j) { return j['نص']; }))); else box.appendChild(el('p', '', sm2['نص'])); }
    var fl = n['ملف'];
    if (fl && fl.length) {
      any = true;
      fl.forEach(function (t) {
        var d = el('div', 'pas'); d.appendChild(el('b', '', t['اسم']));
        kv(d, 'أحرف', t['أحرف']); kv(d, 'كلمات', t['كلمات']); kv(d, 'جمل', t['جمل']); kv(d, 'فقرات', t['فقرات']); kv(d, 'لغة', t['لغة']); kv(d, 'تنوع', t['تنوع'] + '٪'); kv(d, 'متوسط الجملة', t['متوسط_الجملة']);
        if (t['مبتور']) kv(d, 'مبتور', 'نعم');
        if (t['أبرز'] && t['أبرز'].length) kv(d, 'أبرز', t['أبرز'].map(function (b) { return b['كلمة'] + ' (' + b['تكرار'] + ')'; }).join('، '));
        if (t['عناوين'] && t['عناوين'].length) kv(d, 'عناوين', t['عناوين'].join('، '));
        if (t['جمل_دالة'] && t['جمل_دالة'].length) d.appendChild(listEl(t['جمل_دالة']));
        if (t['تنفيذ']) d.appendChild(outEl(t['تنفيذ']['ناجح'] ? t['تنفيذ']['مخرجات'].map(String) : [t['تنفيذ']['خطأ']], t['تنفيذ']['ناجح']));
        if (t['تشخيص']) d.appendChild(diagEl(t['تشخيص']));
        box.appendChild(d);
      });
    }
    var st = n['خطوات'];
    if (st && st.length) {
      any = true;
      st.forEach(function (sub, i) { var w = el('div', 'step'); w.appendChild(el('h4', '', ar(i + 1) + ') ' + (sub['طلب_الخطوة'] || ''))); w.appendChild(body(sub)); box.appendChild(w); });
      (n['توقفات'] || []).forEach(function (t) { box.appendChild(noteEl(t['سبب'])); });
    }
    return any;
  }
  function answer(r) { var box = body(r); box.appendChild(actions(r, box)); return box; }
  function body(r) {
    var box = el('div'), n = r['نتائج'] || {}, any = false;
    var syn = n['توليف'];
    if (syn && syn['وُجد']) { any = true; box.appendChild(codeBlock(syn['شيفرة'], syn['مصدر'])); if (urlFor(syn['مصدر'])) { var s1 = el('div', 'srcline', 'المصدر: '), a1 = el('a', '', syn['مصدر']); a1.href = urlFor(syn['مصدر']); s1.appendChild(a1); box.appendChild(s1); } }
    else if (syn) { any = true; box.appendChild(noteEl('لا_برنامج_مطابق')); }
    var dg0 = n['دليل'];
    if (dg0) {
      any = true; box.appendChild(el('h4', '', dg0['عنوان']));
      String(dg0['نص']).split(/\n\n+/).forEach(function (t) { if (t.trim()) box.appendChild(el('p', '', t.trim())); });
      if (dg0['شيفرة']) box.appendChild(codeBlock(dg0['شيفرة'], 'مثال'));
      var s0 = el('div', 'srcline', 'المصدر: '), a0 = el('a', '', dg0['رابط']); a0.href = dg0['رابط']; s0.appendChild(a0); box.appendChild(s0);
    }
    var ex = n['تنفيذ'];
    if (ex) { any = true; box.appendChild(outEl(ex['ناجح'] ? ex['مخرجات'].map(String) : ['✗ ' + ex['خطأ']], ex['ناجح'])); }
    var dg = n['تشخيص'];
    if (dg) { any = true; box.appendChild(diagEl(dg)); }
    var ap = n['تطبيق'];
    if (ap) { any = true; box.appendChild(appCard(ap)); }
    var sm = n['خلاصة'];
    if (sm && sm['نص']) { any = true; box.appendChild(el('p', '', sm['نص'])); }
    var pas = n['مستندات'];
    if (pas && pas.length) {
      any = true;
      [['من ملفاتك', function (n) { return !/^(ويب|github)\//.test(n); }], ['المصادر', function (n) { return /^(ويب|github)\//.test(n); }]].forEach(function (g) {
        var part = pas.filter(function (p) { return g[1](String(p['معرف']).split('#')[0]); }); if (!part.length) return;
        box.appendChild(el('h4', '', g[0]));
        part.forEach(function (p) {
          var nm = String(p['معرف']).split('#')[0], q = el('div', 'pas'), u = webUrl[nm], t = u ? el('a', '', nm.replace(/^ويب\//, '')) : el('b', '', nm);
          if (u) { t.href = u; t.target = '_blank'; t.rel = 'noopener'; t.className = 'pl'; }
          var sn = p['مقتطف'] || p['عنوان']; if (u) sn = String(sn).replace(/^[^\n]{1,160}\n\n/, ''); q.appendChild(t);
          var wm = webMeta[nm];
          if (u && wm && !quoteMode) sn = 'غطّى: ' + wm.covered.join('، ') + ' · جُلب ' + wm.at + ' · بصمة ' + wm.hash;
          else if (u && wm) sn = sn + ' [جُلب ' + wm.at + ' · بصمة ' + wm.hash + ']';
          q.appendChild(el('span', '', sn)); box.appendChild(q);
        });
      });
    }
    var src = n['استرجاع'];
    if (src && src.length && !(syn && syn['وُجد'])) {
      var links = src.filter(function (s) { return urlFor(s['معرف']); });
      if (links.length) { any = true; box.appendChild(el('h4', '', 'من معرفة الموقع')); var sc = el('div', 'src'); links.forEach(function (s) { var a = el('a', '', s['عنوان']); a.href = urlFor(s['معرف']); sc.appendChild(a); }); box.appendChild(sc); }
    }
    if (n['لغات'] && n['لغات'].length && n['معلّق']) {
      any = true; var lr = el('div', 'fr'); lr.setAttribute('role', 'group'); lr.setAttribute('aria-label', 'اللغة');
      n['لغات'].forEach(function (lg) { var b = el('button', 'ibtn', lg); b.type = 'button'; b.onclick = function () { inp.value = lg; go(); }; lr.appendChild(b); });
      box.appendChild(lr);
    }
    if (dataBlocks(r, n, box)) any = true;
    if (r['حالة_نظام']) { any = true; box.appendChild(noteEl(r['حالة_نظام'])); if (r['إعداد_نموذج']) box.appendChild(llmCard(r['إعداد_نموذج'])); }
    if (!any) {
      if (String(r['رد'] || '').trim()) box.appendChild(rich(r['رد'])); else box.appendChild(noteEl(n['حالة'] || 'لا_نتائج'));
    } else if (n['حالة'] && !String(r['رد'] || '').trim()) box.appendChild(noteEl(n['حالة']));
    return box;
  }
  // تطبيقات المحيط: بطاقة في الحوار، وفتحها في إطار معزول فوق الصفحة
  var tplCache = null;
  function loadApp() { return window.NawaApp ? Promise.resolve() : new Promise(function (res, rej) { var sc = document.createElement('script'); sc.src = '/assets/nawa.app.js'; sc.onload = res; sc.onerror = rej; document.head.appendChild(sc); }); }
  function loadTpl() { return tplCache ? Promise.resolve(tplCache) : fetch('/assets/nawa.templates.json').then(function (r) { return r.json(); }).then(function (j) { return (tplCache = j); }); }
  function openApp(ap) {
    var ov = el('div', 'ov open'), dlg = el('div', 'dlg appdlg'), hd = el('header'), h = el('h2', '', ap['عنوان']), cl = el('button', 'ibtn', 'إغلاق'), body = el('div', 'appbody'), handle = null;
    hd.appendChild(h); hd.appendChild(cl); dlg.appendChild(hd); dlg.appendChild(body); ov.appendChild(dlg); document.body.appendChild(ov);
    function close() { if (handle) handle.destroy(); ov.remove(); }
    cl.onclick = close; ov.onclick = function (e) { if (e.target === ov) close(); };
    Promise.all([loadApp(), loadTpl(), window.NawaCore.init()]).then(function (x) { return window.NawaApp.run(window.NawaCore, x[1][ap['اسم']], body); }).then(function (hnd) { handle = hnd; }, function () { body.textContent = 'تعذّر فتح التطبيق'; });
  }
  function appCard(ap) {
    var c = el('div', 'appcard'), t = el('b', '', ap['عنوان']), d = el('span', '', ap['وصف']), b = el('button', 'abtn', 'فتح');
    b.onclick = function () { openApp(ap); };
    c.appendChild(t); c.appendChild(d); c.appendChild(b); return c;
  }
  // إجراءات الإجابة: نسخ، تقييم، حفظ، والمسار الذي مرّت به المحركات
  // نص الإجابة بفواصل الأسطر الصحيحة (بدل innerText لعقدة غير معروضة)
  function textOf(n) {
    if (n.nodeType === 3) return n.nodeValue;
    if (n.nodeType !== 1) return '';
    var c = n.classList;
    if (c && (c.contains('acts') || c.contains('trace') || c.contains('out'))) return '';
    var t = n.tagName, inner = [].slice.call(n.childNodes).map(textOf).join('');
    if (t === 'LI') return (c.contains('sub') ? '  • ' : '- ') + inner + '\n';
    if (t === 'P' || t === 'UL' || t === 'H4') return inner.replace(/\n+$/, '') + '\n\n';
    if (t === 'PRE') return '```\n' + inner + '\n```\n\n';
    if (c && (c.contains('pas') || c.contains('diag') || c.contains('srcline'))) return inner.replace(/\n+$/, '') + '\n\n';
    if (t === 'BUTTON' || t === 'A' && c.contains('x')) return t === 'A' ? inner : '';
    return inner;
  }
  function plainOf(box) { return textOf(box).replace(/\n{3,}/g, '\n\n').trim(); }
  function entryOf(r) { return curConv && curConv.msgs.filter(function (m) { return m.res === r; })[0]; }
  function actions(r, box) {
    var a = el('div', 'acts'), cp = ibtn(IC.copy, 'نسخ'), up = ibtn(IC.up, ''), dn = ibtn(IC.down, ''), ex = ibtn(IC.save, 'حفظ المحادثة'), tr = ibtn(IC.path, 'المسار');
    up.title = 'إجابة مفيدة'; dn.title = 'إجابة غير مفيدة';
    var en = entryOf(r); if (en && en.fb) (en.fb === 1 ? up : dn).classList.add('on');
    cp.onclick = function () { copyText(plainOf(box)).then(function () { flash(cp, 'نُسخ'); }, function () { flash(cp, 'تعذّر'); }); };
    function vote(v, b, o) { return function () { var e = entryOf(r) || en; if (!e) return; e.fb = e.fb === v ? 0 : v; b.classList.toggle('on', e.fb === v); o.classList.remove('on'); saveConvs(); }; }
    up.onclick = vote(1, up, dn); dn.onclick = vote(-1, dn, up);
    ex.onclick = exportConv;
    var steps = (r['خطة'] || []), tb = null;
    tr.onclick = function () {
      if (tb) { tb.remove(); tb = null; tr.classList.remove('on'); return; }
      tb = el('div', 'trace'); tr.classList.add('on');
      if (!steps.length) tb.appendChild(el('div', 'ts', 'لم تُشغَّل محركات لهذا الطلب.'));
      steps.forEach(function (s) { var d = el('div', 'ts'); d.appendChild(el('b', '', s['محرك'])); d.appendChild(el('span', 's', s['حالة'])); if (s['تفصيل']) d.appendChild(el('em', '', s['تفصيل'])); tb.appendChild(d); });
      box.appendChild(tb);
    };
    [cp, up, dn, ex, tr].forEach(function (b) { a.appendChild(b); });
    return a;
  }
  function exportConv() {
    if (!curConv) return;
    var out = ['# ' + curConv.title, ''];
    curConv.msgs.forEach(function (m) { if (m.role === 'u') out.push('**أنا:** ' + m.text, ''); else out.push('**نواة:** ' + (m.txt || (m.res && m.res['رد']) || m.text || ''), ''); });
    var blob = new Blob([out.join('\n')], { type: 'text/markdown;charset=utf-8' }), a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'محادثة-نواة.md'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function go() {
    var t = inp.value.trim(); if (!t || busyAsk) return;
    hideHero(); if (PX.go) PX.go();
    if (!curConv) { curConv = { id: Date.now(), title: t.slice(0, 48), msgs: [], temp: tempMode }; if (curProj) curConv.proj = Number(curProj); if (!tempMode) convs.unshift(curConv); }
    if (editIdx !== null) {
      var at = editIdx; cancelEdit();
      [].slice.call(col.querySelectorAll('.msg')).forEach(function (n) { if (Number(n.dataset.i) >= at) n.remove(); });
      if (PX.beforeTrunc) PX.beforeTrunc(at);
      curConv.msgs.length = at;
    }
    msg('u', t, curConv.msgs.length); inp.value = ''; busyAsk = true; grow();
    curConv.msgs.push({ role: 'u', text: t }); if (PX.afterUser) PX.afterUser(curConv.msgs.length - 1);
    var dots = el('div', 'dots'); dots.innerHTML = '<i></i><i></i><i></i>'; var pending = msg('a', dots, curConv.msgs.length), my = ++reqId; curPending = pending;
    col.querySelectorAll('.sugg,.acts .rt').forEach(function (n) { n.remove(); });
    var mr = null; try { var mt = window.NawaMorph && window.NawaMorph.analyze(t); if (mt) mr = { 'نوع': 'صرف_ذري', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'صرف_ذري', 'حالة': 'نُفّذ', 'تفصيل': 'تحليل بالوزن على الحروف الذرية' }], 'نتائج': { 'صرف_ذري': mt }, 'ذكريات': [], 'رد': '' }; } catch (e) { mr = null; }
    var dia = null; try { if (!mr && window.NawaDia && window.NawaDia.wants(t)) dia = window.NawaDia.run(t).then(function (txt) { return { 'نوع': 'تشكيل', 'ثقة': 94, 'لغة': '', 'خطة': [{ 'محرك': 'مشكّل_عصبي', 'حالة': 'نُفّذ', 'تفصيل': 'نموذج Transformer مدرَّب من الصفر، خطؤه ٥٫٦٪ على اختبار مستقل' }], 'نتائج': {}, 'ذكريات': [], 'رد': txt }; }); } catch (e) { dia = null; }
    var sc0 = null; try { if (!mr && !dia && (SCOPE_SET.test(t) || SCOPE_OFF.test(t) || SCOPE_TRAIN.test(t))) sc0 = scopeCommand(t).then(function (d) { return d == null ? null : { 'نوع': 'نطاق_بحثي', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'نطاق_بحثي', 'حالة': 'نُفّذ', 'تفصيل': 'تعيين نطاق المهمة وتهيئته' }], 'نتائج': d['حالة'] ? { 'حالة': d['حالة'] } : { 'نطاق': d }, 'ذكريات': [], 'رد': '' }; }); } catch (e) { sc0 = null; }
    var fq = null; try { if (!mr && !dia && window.NawaFiqh && window.NawaFiqh.wants(t)) fq = window.NawaFiqh.run(t).then(function (rows) { return { 'نوع': 'بحث_فقهي', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'فهرس_نصوص', 'حالة': 'نُفّذ', 'تفصيل': 'نصوص حرفية بمواضعها من كتب الشافعية' }], 'نتائج': rows.length ? { 'فقه': rows } : { 'حالة': 'لا_نتائج' }, 'ذكريات': [], 'رد': '' }; }); } catch (e) { fq = null; }
    completeVerse(t).catch(function () { return null; }).then(function (vc) { return vc ? { 'نوع': 'استرجاع', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'استرجاع_حرفي', 'حالة': 'نُفّذ', 'تفصيل': 'نص المصحف' }], 'نتائج': {}, 'ذكريات': [], 'رد': vc } : (mr ? Promise.resolve(mr) : dia ? dia : sc0 ? sc0 : fq ? fq : init().then(function () { return call('نية', t).then(function (n) { return n.نية; }, function () { return ''; }); }).then(function (nia) { return prepareLinked(t, nia).catch(function () {}); }).then(function () { return call('اسأل', t); }).then(function (r0) { return r0; })); }).then(function (r) { return r && r['نوع'] !== 'استرجاع' && r['نوع'] !== 'توليد' && wantLib(r) ? library(r, t, pending) : r; }).then(function (r) {
      if (my !== reqId) return 'x';
      var en = { role: 'a', res: r }; curConv.msgs.push(en);
      var isNote = !String(r['رد'] || '').trim() && !hasData(r); if (isNote) en.notice = true;
      var node = answer(r); pending.querySelector('.tx').replaceChildren(node); en.txt = isNote ? '' : plainOf(node); addExtras(r, node, t, curConv.msgs.length - 2); if (SET.autotrace) { var trb = node.querySelectorAll('.acts button'); if (trb.length) trb[trb.length - 1].click(); }
    }, function (err) {
      if (my !== reqId) return 'x';
      pending.querySelector('.tx').replaceChildren(noteEl('فشل_الطلب')); curConv.msgs.push({ role: 'a', notice: true, text: '' });
    }).then(function (x) { if (x === 'x') return; busyAsk = false; curPending = null; grow(); saveConvs(); renderHist(); scroll.scrollTop = scroll.scrollHeight; if (PX.trace) PX.trace(t, curConv); });
  }

  // ===== خانة التوليد: الكلام العام يمرّ على نموذج توليد بسجلّ حواري كامل، والمحركات أدوات تُستدعى عند الحاجة =====
  // هل في الردّ بيانات منظمة غير وسم النية والحالة؟
  function hasData(r) { var n = (r && r['نتائج']) || {}; return Object.keys(n).some(function (k) { return k !== 'نية' && k !== 'حالة'; }); }
  function hasAttached() { try { return Object.keys(docs).length > 0 || Object.keys(linked).length > 0; } catch (e) { return false; } }
  function isGeneral(r) {
    if (!r) return false;
    if (r['نوع'] === 'حوار' || r['نوع'] === 'خارج_النطاق' || r['نوع'] === 'إحالة' || r['نوع'] === 'دراسة_نص' || r['نوع'] === '') return true;
    // مهام لغوية عامة يؤديها نموذج التوليد أفضل مما تؤديه المحركات: تلخيص واختصار وتحليل لنص مكتوب في الرسالة (لا ملف مرفق)، وخطة مركبة لا تحمل جوابًا، وسؤال تعلّم عام
    if (r['نوع'] === 'خطة_مركبة' || r['نوع'] === 'سؤال_لغة') return true;
    if ((r['نوع'] === 'تلخيص' || r['نوع'] === 'اختصار' || r['نوع'] === 'تحليل_ملف') && (!hasAttached() || (window.NawaLLM && window.NawaLLM.enabled() && !window.NawaLLM.isLocal() && Object.keys(attached).length))) return true;
    // طلب تخريج حديث بلا نص مقتبس بين علامتَي الاقتباس: محرك «تخريج_اقتباس» لا يعمل إلا على نص مقتبس يُحدَّد موضعه في ملفات، فلا يصلح جوابًا؛ يُجاب بالمكتبة والتوليد
    if (r['نوع'] === 'تخريج' && ((r['نتائج'] || {})['حالة'] === 'لا_اقتباس')) return true;
    // لا محرك أنتج شيئًا (ردّ فارغ ولا نتائج بنيوية ولا حالة): السؤال للتوليد
    var n = r['نتائج'] || {};
    return !String(r['رد'] || '').trim() && !n['حالة'] && !hasData(r);
  }
  function llmMessages(t, withTools) {
    var h = [], ms = curConv ? curConv.msgs : [];
    ms.slice(-12).forEach(function (m) { if (m.notice) return; if (m.role === 'u') h.push({ role: 'user', content: m.text }); else { var a = m.txt || (m.res && m.res['رد']) || m.text; if (a) h.push({ role: 'assistant', content: String(a).slice(0, 1800) }); } });
    if (!h.length || h[h.length - 1].role !== 'user') h.push({ role: 'user', content: t });
    var sys = window.NawaLLM.system(lastSources, window.NawaLLM.modelName()) + (withTools && Object.keys(attached).length ? '\n\nأرفق المستخدم الملفات: ' + Object.keys(attached).slice(0, 10).join('، ') + '. للعمل عليها (تلخيص، تحليل، ترجمة، تدقيق) اقرأها بـ attachments_read أولًا ثم أجب من نصها.' : '') + (withTools ? '\n\nلديك أدوات للموصّلات المفعّلة. استعملها حين يحتاج الجواب إلى معلومة محدّثة أو إلى ما في ملفات المستخدم ومستودعاته، واعتمد على نتائجها واذكر مصدرها، ولا تستدعها فيما تعرفه أو في الحوار العادي. للتشكيل والفقه والصرف والمصحف أدوات متخصصة هي المرجع: استعملها ولا تجب من ذاكرتك، وانقل نصوصها كما هي مع نسبتها. ويكيبيديا للاستئناس وتحديد الاتجاه فقط وليست مرجعًا: لا تجزم بما أخذته منها وحدها، وعند الحاجة إلى توثيق ابحث في المكتبة (library_search) ثم اذكر المصدر الموثّق، وقل صراحة إن لم تجد له توثيقًا.' : '');
    return [{ role: 'system', content: sys + (PX.sys ? PX.sys() : '') }].concat(h);
  }
  function llmCard(t) {
    var box = el('div', 'llmcard'), L = window.NawaLLM;
    box.appendChild(el('p', '', 'للمحادثة العامة يعمل نموذج مفتوح الأوزان على جهازك، دون مفاتيح ودون إرسال رسائلك إلى أحد:'));
    var row = el('div', 'fr');
    var b1 = el('button', 'ibtn', L.hasGPU() ? 'نموذج على جهازي (تنزيل ' + L.local.light.size + ' مرة واحدة، يُنصح بالواي فاي)' : 'نموذج على جهازي (يحتاج متصفحًا يدعم WebGPU: كروم أو إيدج على الحاسوب)');
    b1.type = 'button'; if (!L.hasGPU()) b1.disabled = true;
    b1.onclick = function () { L.useLocal(); inp.value = t; go(); };
    row.appendChild(b1); box.appendChild(row);
    return box;
  }
  // يعيد ردًّا جاهزًا للعرض: يبثّ التوليد في فقاعة الانتظار ثم يعيد النتيجة النهائية
  // مصدر القرآن للتحقق من الآيات المنسوبة: ملف الآيات (تنزيل، بلا تشكيل زائد) يُجلب عند الحاجة فقط، ويُنتقى منه عدد قليل من الآيات الأقرب لنص المخرجات (مع جاراتها) فيحكم عليها محرك التحقق الحرفي نفسه
  var quranData = null, quranIdx = null;
  function qnorm(s) { return (String(s).replace(/[\u064B-\u0670\u0640]/g, '').replace(/[إأآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').match(/[ء-ي]+/g)) || []; }
  async function quranSources(out) {
    if (!quranData) { var rs = await fetch('/assets/quran/quran.json'); quranData = await rs.json(); }
    if (!quranIdx) { quranIdx = new Map(); quranData.forEach(function (v, i) { var seen = {}; qnorm(v[2]).forEach(function (w) { if (!seen[w]) { seen[w] = 1; var a = quranIdx.get(w); if (a) a.push(i); else quranIdx.set(w, [i]); } }); }); }
    var score = new Map(), ws = {};
    qnorm(out).forEach(function (w) { ws[w] = 1; });
    Object.keys(ws).forEach(function (w) { var a = quranIdx.get(w); if (!a || a.length > 600) return; var wt = 1 / Math.log(2 + a.length); a.forEach(function (i) { score.set(i, (score.get(i) || 0) + wt); }); });
    var top = Array.from(score.entries()).sort(function (x, y) { return y[1] - x[1]; }).slice(0, 30), pick = {};
    top.forEach(function (e) { for (var d = -1; d <= 1; d++) { var j = e[0] + d; if (j >= 0 && j < quranData.length) pick[j] = 1; } });
    return Object.keys(pick).map(Number).sort(function (x, y) { return x - y; }).map(function (i) { var v = quranData[i]; return { 'مصدر': 'القرآن الكريم — سورة ' + v[0] + ' آية ' + v[1], 'نص': v[2] }; });
  }
  // أسئلة المصحف تُجاب بالاسترجاع الحرفي من نصه بلا نموذج توليد: إكمال آية من بدايتها، وتعيين موضع عبارة، وعرض آية بالاسم أو بالرقم
  var SURAH = 'الفاتحة،البقرة،آل عمران،النساء،المائدة،الأنعام،الأعراف،الأنفال،التوبة،يونس،هود،يوسف،الرعد،إبراهيم،الحجر،النحل،الإسراء،الكهف،مريم،طه،الأنبياء،الحج،المؤمنون،النور،الفرقان،الشعراء،النمل،القصص،العنكبوت،الروم،لقمان،السجدة،الأحزاب،سبأ،فاطر،يس،الصافات،ص،الزمر،غافر،فصلت،الشورى،الزخرف،الدخان،الجاثية،الأحقاف،محمد،الفتح،الحجرات،ق،الذاريات،الطور،النجم،القمر،الرحمن،الواقعة،الحديد،المجادلة،الحشر،الممتحنة،الصف،الجمعة،المنافقون،التغابن،الطلاق،التحريم،الملك،القلم،الحاقة،المعارج،نوح،الجن،المزمل،المدثر،القيامة،الإنسان،المرسلات،النبأ،النازعات،عبس،التكوير،الانفطار،المطففين،الانشقاق،البروج،الطارق،الأعلى،الغاشية،الفجر،البلد،الشمس،الليل،الضحى،الشرح،التين،العلق،القدر،البينة،الزلزلة،العاديات،القارعة،التكاثر،العصر،الهمزة،الفيل،قريش،الماعون،الكوثر،الكافرون،النصر،المسد،الإخلاص،الفلق،الناس'.split('،');
  function vtext(v) { return (v[1] === 1 && v[0] !== 1 && v[0] !== 9) ? v[2].split(' ').slice(4).join(' ') : v[2]; }
  function fmtVerses(vs) { return vs.map(function (v) { return '﴿' + vtext(v) + '﴾\n— سورة ' + SURAH[v[0] - 1] + '، الآية ' + v[1]; }).join('\n\n'); }
  function findPhrase(q, from, max) {
    var hits = [];
    for (var i = 0; i < quranData.length && hits.length < max; i++) {
      var w = qnorm(quranData[i][2]);
      for (var k = 0; k + q.length <= w.length; k++) { if (from && k) break; var ok = true; for (var j = 0; j < q.length; j++) if (w[k + j] !== q[j]) { ok = false; break; } if (ok) { hits.push(quranData[i]); break; } }
    }
    return hits;
  }
  // محلّل أسئلة المصحف: لا يعتمد صيغًا محفوظة للأوامر بل يستخرج (١) مرجعًا: اسم سورة مع رقم آية أو دونه، أو «آية الكرسي»؛ (٢) عبارة: أطول نافذة متصلة من كلمات السؤال توجد في المصحف بعد حذف كلمات الأمر. يُفعَّل بوجود كلمة قصدٍ ونافذة من كلمتين فأكثر، أو بنافذة من أربع كلمات فأكثر تغطي معظم السؤال
  var Q_CMD = new Set(('اكمل كمل اتمم تابع تكمله تتمه بعد ما هي هو الايه اية ايه الاية قوله قول تعالي الله اين وردت ورد جاءت جاء في اي من سوره سورة اقرا اذكر هات اعرض لي كامله كاملا ارني اريد عبارة عباره التي فيها الذي').split(' '));
  var Q_INTENT = new Set(('اكمل كمل اتمم تابع تكمله تتمه بعد قوله ورد وردت اين').split(' '));
  var Q_ARNUM = { '٠': 0, '١': 1, '٢': 2, '٣': 3, '٤': 4, '٥': 5, '٦': 6, '٧': 7, '٨': 8, '٩': 9 };
  function toNum(x) { return Number(String(x).replace(/[٠-٩]/g, function (d) { return Q_ARNUM[d]; })); }
  var SURAH_N = null;
  async function completeVerse(t) {
    if (/(معنى|تفسير|شرح|لماذا|سبب نزول|حكم|أعرب|اعرب|إعراب|اعراب|حلل|حلّل|وزن|جذر|شكّل|شكل|تشكيل|صرف|ترجم|لخص|لخّص|عرّف|عرف)/.test(t)) return null;
    if (!SURAH_N) SURAH_N = SURAH.map(function (n) { return qnorm(n).join(''); });
    var raw = t.replace(/[﴿﴾{}«»"]/g, ' '), toks = qnorm(raw);
    if (!toks.length) return null;
    var hasSurahWord = toks.indexOf('سوره') >= 0, numMatch = raw.match(/[0-9٠-٩]+/g), hasAyah = toks.some(function (w) { return w === 'ايه' || w === 'اية'; });
    // (١) آية الكرسي
    if (/(^|\s)(?:آية|اية|الآية|الاية)\s+الكرسي/.test(raw)) { await loadQuran(); return fmtVerses(quranData.filter(function (x) { return x[0] === 2 && x[1] === 255; })); }
    // (٢) مرجع بالاسم والرقم: اسم السورة يُعدّ مرجعًا إن سبقته كلمة «سورة» أو جاور رقمًا (ليلتبس «في أي سورة قوله الجن…» بسورة الجن)
    var sn = 0, rt = raw.match(/[ء-يً-ْ]+|[0-9٠-٩]+/g) || [];
    var isNum = function (x) { return x != null && /^[0-9٠-٩]+$/.test(x); }, nz = function (x) { return qnorm(x).join(''); };
    for (var k = 0; k < rt.length && !sn; k++) {
      if (isNum(rt[k])) continue; var w = nz(rt[k]), w2 = w.replace(/^ال/, '');
      var anchored = (k > 0 && nz(rt[k - 1]) === 'سوره') || isNum(rt[k - 1]) || isNum(rt[k + 1]);
      if (!anchored) continue;
      for (var n = 0; n < SURAH_N.length; n++) { if (SURAH_N[n] === w || SURAH_N[n].replace(/^ال/, '') === w2) { sn = n + 1; break; } }
    }
    if (sn) {
      var an = numMatch ? toNum(numMatch[numMatch.length - 1]) : 0;
      await loadQuran();
      var vs = quranData.filter(function (x) { return x[0] === sn; });
      if (an) { var v = vs.filter(function (x) { return x[1] === an; }); return v.length ? fmtVerses(v) : 'سورة ' + SURAH[sn - 1] + ' فيها ' + vs.length + ' آية.'; }
      if (vs.length <= 12) return '﴿سورة ' + SURAH[sn - 1] + '﴾\n\n' + vs.map(function (v) { return vtext(v) + ' (' + v[1] + ')'; }).join('\n');
      return 'سورة ' + SURAH[sn - 1] + ' فيها ' + vs.length + ' آية؛ اطلب آية منها برقمها.\n\n' + fmtVerses(vs.slice(0, 1));
    }
    // (٣) عبارة: أطول نافذة متصلة موجودة في المصحف
    var intent = toks.some(function (w) { return Q_INTENT.has(w); }) || /في\s+أي\s+(?:سورة|آية|اية)|من\s+أي\s+سورة|ما\s+(?:هي\s+)?(?:الآية|الاية)\s+التي/.test(raw), c = toks.slice(); while (c.length && Q_CMD.has(c[0])) c.shift(); while (c.length && Q_CMD.has(c[c.length - 1])) c.pop();
    if (c.length < 2 || (!intent && c.length < 4)) return null;
    await loadQuran();
    for (var L = c.length; L >= 2; L--) {
      if (!intent && L < 4) break;
      if (L < c.length * 0.6) break;
      for (var st = 0; st + L <= c.length; st++) { var hits = findPhrase(c.slice(st, st + L), false, 5); if (hits.length) return fmtVerses(hits); }
    }
    return null;
  }
  async function loadQuran() { if (!quranData) { var rs = await fetch('/assets/quran/quran.json'); quranData = await rs.json(); } }
  // المكتبة: نصوص مفتوحة حرفية بعزوها؛ مع النموذج المحلي تُعطى مصادرَ للتوليد المقيَّد، وبدونه تُعرض مقتطفاتها كما هي
  function snippet(p, k) {
    var tx = p.text.replace(/\s+/g, ' '), at = 0;
    for (var i = 0; i < k.length; i++) { var j = qnormIdx(tx, k[i]); if (j >= 0) { at = j; break; } }
    var a = Math.max(0, at - 160), b = Math.min(tx.length, a + 560);
    return (a > 0 ? '… ' : '') + tx.slice(a, b).trim() + (b < tx.length ? ' …' : '');
  }
  function qnormIdx(tx, tok) { var m = new RegExp(tok.split('').join('[\\u064B-\\u0652\\u0640]*')).exec(tx); return m ? m.index : -1; }
  function wantLib(r) {
    if (isGeneral(r)) return true;
    if (!r) return false;
    if (r['نوع'] === 'شرح_مفهوم' || r['نوع'] === 'بحث_معرفة') return true;
    var n = r['نتائج'] || {}, ks = Object.keys(n).filter(function (k) { return k !== 'مستندات' && k !== 'خلاصة'; });
    if (n['مستندات'] && n['مستندات'].length && !ks.length) return true;
    return !!(n['مستندات'] && n['مستندات'].some(function (p) { return /^(ويب|github)\//.test(String(p['معرف'] || '')); }));
  }
  function webOnly(r) { var d = r && r['نتائج'] && r['نتائج']['مستندات']; return !!(d && d.length && d.every(function (p) { return /^(ويب|github)\//.test(String(p['معرف'] || '')); })); }
  async function library(r0, t, pending) {
    var R = window.NawaRetrieve, ps = [];
    if (R && R.keyTokens(t).length >= 1) {
      try { pending.querySelector('.tx').replaceChildren(thinking()); ps = await Promise.race([R.search(t), new Promise(function (res) { setTimeout(function () { res([]); }, 15000); })]); } catch (e) { ps = []; }
    }
    // لا نتائج من المكتبة: السؤال العام، وما لم يجد المحرك له إلا مقتطفات ويب خام، يجيب عنه النموذج حوارًا مستندًا إلى المصادر المجلوبة؛ وشروح ضاد الموثّقة تبقى من المحرك
    if (!ps.length) return (isGeneral(r0) || (window.NawaLLM && window.NawaLLM.enabled() && webOnly(r0))) ? generate(r0, t, pending) : r0;
    lastSources = ps.map(function (p) { return { name: R.cite(p), url: '', text: p.text.slice(0, 1500) }; });
    if (window.NawaLLM && window.NawaLLM.enabled()) return generate(r0, t, pending);
    var k = R.keyTokens(t), out = ps.slice(0, 3).map(function (p) { return '«' + snippet(p, k) + '»\n— ' + R.cite(p); }).join('\n\n');
    return { 'نوع': 'استرجاع', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'استرجاع_حرفي', 'حالة': 'نُفّذ', 'تفصيل': 'مكتبة النصوص' }], 'نتائج': {}, 'ذكريات': [], 'رد': out };
  }
  // ===== أدوات الموصّلات: النموذج يطلبها أثناء الحوار فينفّذها المتصفح ويعيد نتائجها إليه =====
  var TOOL_LABEL = { attachments_list: 'المرفقات', attachments_read: 'المرفقات', library_search: 'المكتبة', diacritize: 'المشكّل', fiqh_search: 'الفقه', morph_analyze: 'الصرف', quran_lookup: 'المصحف', wikipedia: 'ويكيبيديا', github_files: 'مستودع GitHub', github_read: 'مستودع GitHub', files_list: 'ملفاتك', files_read: 'ملفاتك' };
  function connectorTools() {
    var T = [], on = navigator.onLine !== false;
    if (window.NawaDia) T.push({ name: 'diacritize', description: 'تشكيل نص عربي بالمشكّل العصبي المدرَّب لدينا (الحد ٦٠٠ حرف). استعمله حين يطلب المستخدم تشكيل نص ولا تشكّل من عندك.', parameters: { type: 'object', properties: { text: { type: 'string', description: 'النص العربي المراد تشكيله' } }, required: ['text'] } });
    if (window.NawaFiqh) T.push({ name: 'fiqh_search', description: 'بحث في نصوص كتب الفقه الشافعي (الحاوي، المهذب، التنبيه وغيرها) يعيد نصوصًا حرفية بكتابها وجزئها وصفحتها. لا تفتِ من عندك؛ انقل النص ونسبته.', parameters: { type: 'object', properties: { query: { type: 'string', description: 'المسألة أو عباراتها' } }, required: ['query'] } });
    if (window.NawaMorph) T.push({ name: 'morph_analyze', description: 'تحليل صرفي لكلمة عربية بالمحلل الذري: الجذر والوزن والنوع والباب ؛ يشترط كلمة مشكولة فشكّلها قبل الاستدعاء.', parameters: { type: 'object', properties: { word: { type: 'string', description: 'كلمة عربية واحدة' } }, required: ['word'] } });
    T.push({ name: 'quran_lookup', description: 'نص آية من المصحف حرفيًا بمرجعها: بالاسم والرقم (سورة البقرة آية 255) أو بإكمال بداية آية. لا تنقل آية من الذاكرة.', parameters: { type: 'object', properties: { query: { type: 'string', description: 'مرجع الآية أو بدايتها' } }, required: ['query'] } });
    if (window.NawaRetrieve) T.push({ name: 'library_search', description: 'بحث حرفي في مكتبة النصوص الموثّقة (كتب وأحاديث وعلل ونحوها) يعيد مقاطع مقتبسة بنصها مع اسم الكتاب والموضع. هو المصدر المقدَّم للتوثيق.', parameters: { type: 'object', properties: { query: { type: 'string', description: 'عبارة البحث بالعربية' } }, required: ['query'] } });
    if (SRC.wiki && on) T.push({ name: 'wikipedia', description: 'بحث في ويكيبيديا (العربية ثم الإنجليزية) للاستئناس وتحديد الاتجاه فقط، وليست مرجعًا موثّقًا؛ ما يخرج منه يُتحقَّق منه ببحث أعمق قبل الجزم.', parameters: { type: 'object', properties: { query: { type: 'string', description: 'عبارة البحث' } }, required: ['query'] } });
    if (SRC.github && repos.length && on) {
      T.push({ name: 'github_files', description: 'يعرض مسارات الملفات التي يطابق مسارها عبارة البحث داخل مستودع مربوط. المستودعات المربوطة: ' + repos.join('، '), parameters: { type: 'object', properties: { repo: { type: 'string', description: 'المالك/المستودع' }, query: { type: 'string', description: 'جزء من اسم الملف أو مساره' } }, required: ['repo', 'query'] } });
      T.push({ name: 'github_read', description: 'يقرأ نص ملف من مستودع مربوط بمساره الكامل.', parameters: { type: 'object', properties: { repo: { type: 'string', description: 'المالك/المستودع' }, path: { type: 'string', description: 'المسار داخل المستودع' } }, required: ['repo', 'path'] } });
    }
    if (Object.keys(attached).length) {
      T.push({ name: 'attachments_list', description: 'يعرض أسماء الملفات التي أرفقها المستخدم في هذه المحادثة وأطوالها.' });
      T.push({ name: 'attachments_read', description: 'يقرأ نص ملف أرفقه المستخدم باسمه، ويمكن طلب جزء منه بالموضع. للتلخيص والتحليل والترجمة والتدقيق على الملف.', parameters: { type: 'object', properties: { name: { type: 'string', description: 'اسم الملف كما يعرضه attachments_list' }, from: { type: 'integer', description: 'موضع البداية بالحرف (اختياري)' } }, required: ['name'] } });
    }
    if (SRC.files && Object.keys(linked).length) {
      T.push({ name: 'files_list', description: 'يعرض أسماء الملفات التي ربطها المستخدم بالتطبيق.' });
      T.push({ name: 'files_read', description: 'يقرأ نص ملف ربطه المستخدم باسمه (كما يعرضه files_list)، ويمكن طلب جزء منه بالموضع.', parameters: { type: 'object', properties: { name: { type: 'string', description: 'اسم الملف' }, from: { type: 'number', description: 'موضع البداية بالحروف (اختياري)' } }, required: ['name'] } });
    }
    return T;
  }
  function noteSource(name, text) { if (!lastSources.some(function (x) { return x.name === name; })) lastSources.push({ name: name, url: '', text: String(text).slice(0, 1500) }); }
  async function runTool(name, a) {
    a = a || {};
    if (name === 'diacritize') { var dt = String(a.text || '').trim(); if (!dt || !window.NawaDia) return 'لا نص.'; try { noteSource('المشكّل العصبي', ''); return String(await window.NawaDia.run(dt)); } catch (e) { return 'تعذّر التشكيل.'; } }
    if (name === 'fiqh_search') { var fq2 = String(a.query || '').trim(); if (!fq2 || !window.NawaFiqh) return 'لا عبارة بحث.'; try { var rw = await window.NawaFiqh.run(fq2); if (!rw.length) return 'لا نصوص مطابقة في كتب الفقه المفهرسة.'; rw.forEach(function (x) { noteSource(x['كتاب'] + ' ج' + x['جزء'] + ' ص' + x['صفحة'], x['نص']); }); return rw.map(function (x) { return '«' + x['نص'] + '»\n— ' + x['كتاب'] + ' ج' + x['جزء'] + ' ص' + x['صفحة']; }).join('\n\n'); } catch (e) { return 'تعذّر البحث في الفقه.'; } }
    if (name === 'morph_analyze') {
      var w = String(a.word || '').trim().split(/\s+/)[0]; if (!w || !window.NawaMorph) return 'لا كلمة.';
      try {
        var hasH = /[\u064B-\u0652]/.test(w);
        if (!hasH) return 'المحلل الصرفي يشترط كلمة مشكولة؛ أعد الاستدعاء بها مشكولة (مثل: مَكْتُوبٌ).';
        var an = window.NawaMorph.analyzeWord(w);
        if (!an || !an.length) return 'لا تحليل لهذه الكلمة (' + w + ').';
        return 'الكلمة بعد الضبط: ' + w + '\n' + an.slice(0, 5).map(function (x) { return '- ' + x.kind + ' | جذر: ' + x.root + ' | وزن: ' + x.pattern + ' | ' + x.type + (x.bab ? ' | باب: ' + x.bab : ''); }).join('\n');
      } catch (e) { return 'تعذّر التحليل.'; }
    }
    if (name === 'quran_lookup') { var qq = String(a.query || '').trim(); if (!qq) return 'لا مرجع.'; try { var vv = await completeVerse(qq); return vv ? String(vv) : 'لا آية مطابقة في المصحف.'; } catch (e) { return 'تعذّر البحث في المصحف.'; } }
    if (name === 'library_search') {
      var R2 = window.NawaRetrieve, q2 = String(a.query || '').trim(); if (!q2 || !R2) return 'لا عبارة بحث.';
      var ps2 = await Promise.race([R2.search(q2), new Promise(function (res) { setTimeout(function () { res([]); }, 12000); })]).catch(function () { return []; });
      if (!ps2.length) return 'لا مقاطع مطابقة في المكتبة.';
      var k2 = R2.keyTokens(q2); ps2.slice(0, 5).forEach(function (p) { noteSource(R2.cite(p), p.text); });
      return ps2.slice(0, 5).map(function (p) { return '«' + snippet(p, k2) + '»\n— ' + R2.cite(p); }).join('\n\n');
    }
    if (name === 'wikipedia') {
      var q = String(a.query || '').trim(); if (!q) return 'لا عبارة بحث.';
      var docsW = await wikiDocs(q.split(/\s+/).filter(Boolean).slice(0, 8), q);
      if (!docsW.length) return 'لا نتائج في ويكيبيديا لهذه العبارة.';
      return 'للاستئناس فقط، وليس توثيقًا: تحقّق مما يهمّ من مكتبة المستخدم أو بحث أعمق قبل الجزم.\n\n' + docsW.slice(0, 4).map(function (d) { var c = String(d.r.content || ''); noteSource(d.p.replace(/^ويب\//, ''), c); return '[' + d.p.replace(/^ويب\//, '') + ']\n' + c.slice(0, 1800); }).join('\n\n');
    }
    if (name === 'github_files' || name === 'github_read') {
      var rp = String(a.repo || '').trim().replace(/^https?:\/\/github\.com\//, '').replace(/\/$/, '');
      if (repos.indexOf(rp) < 0) return 'هذا المستودع غير مربوط. المربوطة: ' + (repos.join('، ') || 'لا شيء');
      if (name === 'github_files') {
        if (!treeCache[rp]) { var tr = await jget('https://api.github.com/repos/' + rp + '/git/trees/HEAD?recursive=1'); treeCache[rp] = (tr.tree || []).filter(function (x) { return x.type === 'blob' && supportedName(x.path) && (x.size || 0) < 400000; }).map(function (x) { return x.path; }); }
        var qs = normQ(a.query || '').split(/\s+/).filter(Boolean), hit = treeCache[rp].filter(function (pth) { var np = normQ(pth); return !qs.length || qs.every(function (t) { return np.indexOf(t) >= 0; }); }).slice(0, 30);
        return hit.length ? hit.join('\n') : 'لا ملفات مطابقة (عدد ملفات المستودع المقروءة ' + treeCache[rp].length + ').';
      }
      var pth2 = String(a.path || '').replace(/^\/+/, ''); if (!pth2 || /\.\./.test(pth2)) return 'مسار غير صالح.';
      var txt = await tget('https://raw.githubusercontent.com/' + rp + '/HEAD/' + pth2.split('/').map(encodeURIComponent).join('/'));
      noteSource('github/' + rp + '/' + pth2, txt); return txt.slice(0, 6000) + (txt.length > 6000 ? '\n… (اقتُطع؛ الطول ' + txt.length + ' حرفًا)' : '');
    }
    if (name === 'attachments_list') { var an = Object.keys(attached); return an.length ? an.map(function (k) { return k + ' (' + attached[k].length + ' حرفًا)'; }).join('\n') : 'لا مرفقات.'; }
    if (name === 'attachments_read') {
      var q3 = String(a.name || ''), k3 = attached[q3] !== undefined ? q3 : Object.keys(attached).filter(function (k) { return k.split('/').pop() === q3 || k.indexOf(q3) >= 0; })[0];
      if (k3 === undefined) return 'لا مرفق بهذا الاسم. استعمل attachments_list.';
      var f3 = Math.max(0, +a.from || 0), b3 = attached[k3];
      return b3.slice(f3, f3 + 8000) + (b3.length > f3 + 8000 ? '\n… (يتبع؛ الطول ' + b3.length + ' حرفًا، استعمل from=' + (f3 + 8000) + ')' : '');
    }
    if (name === 'files_list') { var ns = Object.keys(linked); return ns.length ? ns.slice(0, 80).join('\n') + (ns.length > 80 ? '\n… و' + (ns.length - 80) + ' آخر' : '') : 'لا ملفات مربوطة.'; }
    if (name === 'files_read') {
      var nm = String(a.name || ''), key = linked[nm] ? nm : Object.keys(linked).filter(function (k) { return k.split('/').pop() === nm || k.indexOf(nm) >= 0; })[0];
      if (!key) return 'لا ملف بهذا الاسم. استعمل files_list لرؤية الأسماء.';
      var rr = await readLinked(key); if (!rr) return 'تعذّرت قراءة الملف (قد يلزم إعادة اختيار المجلد).';
      var from = Math.max(0, +a.from || 0), body = String(rr.content || ''); noteSource(key, body.slice(from));
      return body.slice(from, from + 6000) + (body.length > from + 6000 ? '\n… (يتبع؛ الطول ' + body.length + ' حرفًا، استعمل from=' + (from + 6000) + ')' : '');
    }
    return 'أداة غير معروفة.';
  }
  // نتائج المحرك تُنقل إلى ردّ التوليد إلا مقتطفات الويب الخام: وجودها يجعل الواجهة تعرض بطاقة المصدر بدل نصّ الجواب
  function genResults(r) { if (r && (r['نوع'] === 'تحليل_ملف' || r['نوع'] === 'تلخيص' || r['نوع'] === 'اختصار')) return {}; var n = Object.assign({}, (r && r['نتائج']) || {}); if (webOnly(r)) delete n['مستندات']; return n; }
  async function generate(r, t, pending) {
    var L = window.NawaLLM;
    if (!L.enabled()) return { 'نوع': 'توليد', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'نموذج_توليد', 'حالة': 'غير_متاح', 'تفصيل': 'لم يُفعَّل' }], 'نتائج': {}, 'ذكريات': [], 'رد': '', 'حالة_نظام': 'نموذج_غير_مفعّل', 'إعداد_نموذج': t };
    var tx = pending.querySelector('.tx'), last = 0, out;
    try {
      var tl = L.isLocal() ? [] : connectorTools();
      if (tl.length) {
        // خطوات الأدوات لا تُعلَن في الواجهة: يبقى مؤشّر التفكير حتى يبدأ النص، وتُسجَّل المصادر للمراجعة
        out = await L.chatTools(llmMessages(t, true), tl, runTool, function (txt) { var n = Date.now(); if (n - last > 120) { last = n; tx.replaceChildren(rich(txt)); scroll.scrollTop = scroll.scrollHeight; } }, function () {});
      } else
      out = await L.chat(llmMessages(t), function (txt) { var n = Date.now(); if (n - last > 120) { last = n; tx.replaceChildren(rich(txt)); scroll.scrollTop = scroll.scrollHeight; } }, function (st) { tx.replaceChildren(el('p', '', 'يُهيَّأ النموذج على جهازك…' + (st.progress != null ? ' ' + Math.round(st.progress * 100).toLocaleString('ar-EG') + '٪' : ''))); });
    } catch (e) {
      var m = String(e && e.message);
      var wall = m === 'nogpu' || m === 'cloud:nokey';
      return { 'نوع': 'توليد', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'نموذج_توليد', 'حالة': 'فشل', 'تفصيل': m }], 'نتائج': {}, 'ذكريات': [], 'رد': '', 'حالة_نظام': m === 'nogpu' ? 'لا_webgpu' : wall ? 'نموذج_غير_مفعّل' : 'فشل_التوليد', 'إعداد_نموذج': wall ? t : '' };
    }
    var chk = null;
    var srcs = lastSources.map(function (x) { return { 'مصدر': x.name, 'نص': x.text }; });
    if (/(قال الله|قال تعالى|قوله تعالى|﴿|\{)/.test(out)) { try { srcs = srcs.concat(await quranSources(out)); } catch (e) { /* بلا ملف الآيات يبقى الحكم على المصادر المعروضة فقط */ } }
    try { chk = await call('نقّح_منسوب', out, JSON.stringify(srcs)); } catch (e) { chk = null; }
    if (chk && chk['نص'] !== undefined) out = chk['نص']; else if (/(قال رسول الله|قال الله|قال تعالى|حدثنا|أخبرنا)/.test(out)) out = out.replace(/[^.؟!\n]*(قال رسول الله|قال الله|قال تعالى|حدثنا|أخبرنا)[^.؟!\n]*[.؟!]?/g, '[حُذف نص منسوب لم يثبت في المصادر]');
    var res = { 'نوع': 'توليد', 'ثقة': 100, 'لغة': '', 'خطة': [{ 'محرك': 'نموذج_توليد', 'حالة': 'نُفّذ', 'تفصيل': L.modelName() }], 'نتائج': genResults(r), 'ذكريات': [], 'رد': out };
    return res;
  }
  var hq = '', hlist = null;
  function renderHist() {
    if (!hlist) {
      hist.innerHTML = '<h6>المحادثات</h6>';
      var si = el('input', 'hsearch'); si.type = 'search'; si.placeholder = 'بحث في المحادثات'; si.setAttribute('aria-label', 'بحث في المحادثات');
      si.oninput = function () { hq = si.value.trim(); renderHist(); }; hist.appendChild(si);
      hlist = el('div', 'hlist'); hist.appendChild(hlist);
    }
    hlist.innerHTML = '';
    var list = convs.filter(function (c) { return !hq || c.title.indexOf(hq) >= 0 || c.msgs.some(function (m) { return (m.text || m.txt || '').indexOf(hq) >= 0; }); });
    list.sort(function (x, y) { return (y.pin ? 1 : 0) - (x.pin ? 1 : 0); });
    if (!list.length) { hlist.appendChild(el('div', 'none', convs.length ? 'لا نتائج' : 'لا محادثات بعد')); return; }
    list.forEach(function (c) {
      var row = el('div', 'hi' + (curConv && curConv.id === c.id ? ' on' : '')), b = el('button', '', (c.pin ? '📌 ' : '') + c.title);
      if (c.proj) { var pj = (projects || []).filter(function (x) { return x.id === c.proj; })[0]; if (pj) b.title = pj.name; }
      b.onclick = function () { openConv(c); };
      var acts = el('span', 'hx'), pn = el('button', '', c.pin ? 'إلغاء التثبيت' : 'تثبيت'), rn = el('button', '', 'إعادة تسمية'), dl = el('button', '', 'حذف');
      pn.onclick = function (e) { e.stopPropagation(); c.pin = !c.pin; saveConvs(); renderHist(); };
      rn.onclick = function (e) { e.stopPropagation(); var n = prompt('اسم المحادثة', c.title); if (n && n.trim()) { c.title = n.trim().slice(0, 60); saveConvs(); renderHist(); } };
      dl.onclick = function (e) {
        e.stopPropagation(); if (!confirm('حذف هذه المحادثة؟')) return;
        convs = convs.filter(function (x) { return x !== c; }); saveConvs();
        if (curConv === c) $('#newchat').click(); else renderHist();
      };
      [pn, rn, dl].forEach(function (x) { acts.appendChild(x); }); row.appendChild(b); row.appendChild(acts); hlist.appendChild(row);
    });
  }
  function openConv(c) {
    curConv = c; col.innerHTML = ''; hero = null; if ($('#chips')) $('#chips').style.display = 'none';
    c.msgs.forEach(function (m, i) { if (m.role === 'u') msg('u', m.text, i); else msg('a', m.res ? answer(m.res) : m.text, i); });
    cancelEdit(); renderHist(); $('.side').classList.remove('open');
  }
  $('#newchat').onclick = function () {
    curConv = null; col.innerHTML = ''; clearAttached(); queue = queue.then(function () { return call('صفّر_السياق').catch(function () {}); });
    hero = el('div', 'hero'); hero.id = 'hero'; hero.innerHTML = '<div class="mark">ن</div><h1></h1>'; hero.querySelector('h1').textContent = PX.greetText ? PX.greetText() : 'أهلا بك'; col.appendChild(hero);
    if ($('#chips')) $('#chips').style.display = ''; renderHist(); inp.focus();
  };
  renderHist();

  // زر الانتقال إلى آخر الحديث
  var tb = ibtn(IC.down2, '', 'tobottom'); tb.setAttribute('aria-label', 'إلى آخر المحادثة'); tb.hidden = true; $('.ws').appendChild(tb);
  tb.onclick = function () { scroll.scrollTo({ top: scroll.scrollHeight, behavior: 'smooth' }); };
  scroll.addEventListener('scroll', function () { tb.hidden = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 240; });
  // سجل المحادثات على الشاشات الضيقة
  var hb = ibtn(IC.menu, '', 'hbtn'); hb.setAttribute('aria-label', 'المحادثات'); $('.ws').appendChild(hb);
  var bd = el('div', 'bd'); document.body.appendChild(bd);
  function drawer(on) { $('.side').classList.toggle('open', on); bd.classList.toggle('open', on); }
  hb.onclick = function () { drawer(!$('.side').classList.contains('open')); }; bd.onclick = function () { drawer(false); };
  // اختصارات لوحة المفاتيح
  document.addEventListener('keydown', function (e) {
    var typing = /^(INPUT|TEXTAREA)$/.test((e.target.tagName || '')), mod = e.ctrlKey || e.metaKey;
    if (mod && e.key.toLowerCase() === 'k') { e.preventDefault(); $('#newchat').click(); drawer(false); }
    else if (e.key === 'Escape') { $('#menu').classList.remove('open'); $('#ov').classList.remove('open'); $('#sov').classList.remove('open'); $('#pov').classList.remove('open'); drawer(false); if (editIdx !== null) { cancelEdit(); inp.value = ''; grow(); } }
    else if (e.key === '/' && !typing && !mod) { e.preventDefault(); inp.focus(); }
    else if (e.key === 'ArrowUp' && e.target === inp && !inp.value && curConv) {
      for (var i = curConv.msgs.length - 1; i >= 0; i--) if (curConv.msgs[i].role === 'u') { e.preventDefault(); startEdit(i, curConv.msgs[i].text); break; }
    }
  });

  // ===== قائمة + والموصّلات =====
  var menu = $('#menu');
  $('#plus').onclick = function (e) { e.stopPropagation(); menu.classList.toggle('open'); };
  document.addEventListener('click', function () { menu.classList.remove('open'); });
  menu.querySelectorAll('button').forEach(function (b) { b.onclick = function () { var a = b.dataset.act; fileMode = 'attach'; dirMode = 'attach'; if (a === 'files') $('#fileIn').click(); else if (a === 'images') $('#imgIn').click(); else if (a === 'folder') $('#dirIn').click(); }; });
  function openConn() { renderConnectors(); $('#ov').classList.add('open'); }
  $('#openConn').onclick = openConn;
  $('#closeConn').onclick = function () { $('#ov').classList.remove('open'); };
  $('#ov').onclick = function (e) { if (e.target === this) this.classList.remove('open'); };
  $('#imgIn').onchange = function () { take(this.files, false, 'attach'); this.value = ''; };
  $('#fileIn').onchange = function () { take(this.files, false, fileMode); this.value = ''; };
  $('#dirIn').onchange = function () { var fl = [].slice.call(this.files); if (dirMode === 'attach' && fl.length > 20) { fl = fl.filter(function (f) { return supportedName(f.name); }).slice(0, 20); } take(fl, true, dirMode); this.value = ''; };
  // إفلات الملفات في أي مكان من الصفحة
  window.addEventListener('dragover', function (e) { e.preventDefault(); });
  window.addEventListener('drop', function (e) { if (e.target.closest && e.target.closest('#drop')) return; e.preventDefault(); if (e.dataTransfer && e.dataTransfer.files.length) take(e.dataTransfer.files, false, 'attach'); });

  // ===== إيقاف، إعادة المحاولة، اقتراحات المتابعة =====
  function stopAsk() {
    if (!busyAsk) return;
    reqId++; busyAsk = false;
    if (curPending) { curPending.querySelector('.tx').replaceChildren(el('p', '', 'أُوقف الطلب.')); curPending = null; }
    if (curConv) curConv.msgs.push({ role: 'a', text: 'أُوقف الطلب.' });
    grow(); saveConvs();
  }
  function addExtras(r, node, t, uidx) {
    var a = node.querySelector('.acts');
    if (a) { var rt = ibtn(IC.retry, 'إعادة'); rt.classList.add('rt'); rt.onclick = function (ev) { if (busyAsk) return; if (PX.retry) return PX.retry(rt, ev, t, uidx); editIdx = uidx; inp.value = t; go(); }; a.insertBefore(rt, a.firstChild); }
    var errNote = node.querySelector('.note[data-code="فشل_التوليد"]');
    if (errNote) { var btn = el('button', 'ibtn retry2', 'حاول مجددًا'); btn.type = 'button'; btn.onclick = function () { if (busyAsk) return; editIdx = uidx; inp.value = t; go(); }; errNote.appendChild(btn); }
    var n = r['نتائج'] || {}, qs = [], syn = n['توليف'];
    if (n['دليل']) { qs.push('بسّطه'); qs.push('عمّقه'); }
    else if (syn && syn['وُجد']) { qs.push('شغّله'); qs.push('اشرح الكود'); }
    else if ((n['استرجاع'] && n['استرجاع'].length) || (n['مستندات'] && n['مستندات'].length)) { qs.push('المزيد'); }
    if (!qs.length) return;
    var w = el('div', 'sugg'); qs.forEach(function (q) { var b = el('button', '', q); b.type = 'button'; b.onclick = function () { if (busyAsk) return; inp.value = q; go(); }; w.appendChild(b); });
    node.appendChild(w);
  }

  // ===== الشريط الجانبي: المشاريع والآثار والمهارات والموصّلات، وأسفله الإعدادات =====
  var SET = {}; try { SET = JSON.parse(ls('nawa.set') || '{}'); } catch (e) {}
  function saveSet() { ls('nawa.set', JSON.stringify(SET)); }
  var zoom = Number(ls('nawa.zoom') || 1) || 1; col.style.zoom = zoom;
  var projects = []; try { projects = JSON.parse(ls('nawa.projects') || '[]'); } catch (e) {}
  var curProj = ls('nawa.curProj') || '';
  function saveProj() { ls('nawa.projects', JSON.stringify(projects)); ls('nawa.curProj', curProj); }
  var IC2 = {
    proj: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    art: '<svg viewBox="0 0 24 24"><path d="M8 7 3 12l5 5M16 7l5 5-5 5M14 4l-4 16"/></svg>',
    skill: '<svg viewBox="0 0 24 24"><path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.5 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/></svg>',
    conn: '<svg viewBox="0 0 24 24"><path d="M9 7V3m6 4V3M7 11h10v3a5 5 0 0 1-10 0v-3zM12 19v2"/></svg>'
  };
  var pov = el('div', 'ov'), pd = el('div', 'dlg'), pt = el('h2'), pb = el('div', 'body sbody'), pc = el('button', 'ibtn', 'إغلاق');
  pov.id = 'pov'; pd.setAttribute('role', 'dialog'); pd.setAttribute('aria-modal', 'true');
  var ph = el('header'); ph.appendChild(pt); ph.appendChild(pc); pd.appendChild(ph); pd.appendChild(pb); pov.appendChild(pd); document.body.appendChild(pov);
  pc.onclick = function () { pov.classList.remove('open'); }; pov.onclick = function (e) { if (e.target === pov) pov.classList.remove('open'); };
  function openPanel(title, render) { pt.textContent = title; pb.innerHTML = ''; render(pb); pov.classList.add('open'); drawer(false); }
  function item(titleTxt, sub, actions) { var r = el('div', 'prow'), t = el('div', 't'); t.appendChild(el('b', '', titleTxt)); if (sub) t.appendChild(el('span', '', sub)); r.appendChild(t); (actions || []).forEach(function (a) { var b = el('button', 'ibtn', a[0]); b.type = 'button'; b.onclick = a[1]; r.appendChild(b); }); return r; }
  function empty(txt) { return el('div', 'none', txt); }

  function openProjects() {
    openPanel('المشاريع', function (b) {
      var add = el('button', 'ibtn', 'مشروع جديد'); add.type = 'button';
      add.onclick = function () { var n = prompt('اسم المشروع'); if (!n || !n.trim()) return; projects.unshift({ id: Date.now(), name: n.trim().slice(0, 50), notes: '' }); saveProj(); openProjects(); renderHist(); };
      b.appendChild(add);
      if (!projects.length) b.appendChild(empty('لا مشاريع بعد'));
      projects.forEach(function (pr) {
        var n = convs.filter(function (c) { return c.proj === pr.id; }).length;
        b.appendChild(item(pr.name + (curProj == pr.id ? ' · نشط' : ''), n + ' محادثة' + (pr.notes ? ' — ' + pr.notes : ''), [
          [curProj == pr.id ? 'إلغاء التنشيط' : 'تنشيط', function () { curProj = curProj == pr.id ? '' : String(pr.id); saveProj(); renderHist(); openProjects(); }],
          ['ملاحظات', function () { var t = prompt('ملاحظات المشروع', pr.notes || ''); if (t !== null) { pr.notes = t.trim().slice(0, 200); saveProj(); openProjects(); } }],
          ['حذف', function () { if (!confirm('حذف المشروع؟ تبقى محادثاته.')) return; projects = projects.filter(function (x) { return x !== pr; }); convs.forEach(function (c) { if (c.proj == pr.id) delete c.proj; }); if (curProj == pr.id) curProj = ''; saveProj(); saveConvs(); openProjects(); renderHist(); }]
        ]));
      });
    });
  }
  function artifactsList() {
    var out = [];
    convs.forEach(function (c) { c.msgs.forEach(function (m) { var sy = m.res && m.res['نتائج'] && m.res['نتائج']['توليف']; if (sy && sy['وُجد']) out.push({ conv: c, src: sy['مصدر'], code: sy['شيفرة'] }); }); });
    return out;
  }
  function openArtifacts() {
    openPanel('الآثار', function (b) {
      var list = artifactsList();
      if (!list.length) b.appendChild(empty('البرامج التي تكتبها نواة وتتحقق منها تُجمع هنا'));
      list.forEach(function (a, i) {
        var r = item(a.src.split('/').pop(), a.conv.title, [['نسخ', function () { copyText(a.code); }], ['المحرر', function () { window.open('/editor/?code=' + encodeURIComponent(a.code), '_blank', 'noopener'); }], ['المحادثة', function () { pov.classList.remove('open'); openConv(a.conv); }]]);
        var pre = el('pre', 'aprev'); pre.textContent = a.code.split('\n').slice(0, 6).join('\n'); r.appendChild(pre); b.appendChild(r);
      });
    });
  }
  var SKILLS = [
    ['كتابة برنامج', 'يوفّق برنامجًا موثَّقًا لوصفك ويتحقق منه بالتشغيل قبل أن يعرضه', 'اكتب لي برنامج الأعداد الأولية'],
    ['تشغيل وتشخيص', 'يشغّل شيفرتك في بيئة معزولة ويشخّص الخطأ ويقترح الإصلاح', 'لماذا لا يعمل هذا؟ اطبع(عدادد)'],
    ['شرح اللغة', 'يشرح المفاهيم من الدروس والشروحات والمعجم', 'اشرح لي الإغلاقات'],
    ['تحليل ملف', 'يقيس ملفًا مرفقًا ويستخرج بنيته وأبرز مصطلحاته', 'حلل هذا الملف'],
    ['البحث في الملفات', 'يجلب من ملفاتك المربوطة ما يخص سؤالك', 'ابحث في ملفاتي']
  ];
  function openSkills() {
    openPanel('المهارات', function (b) {
      SKILLS.forEach(function (k) { b.appendChild(item(k[0], k[1], [['جرّب', function () { pov.classList.remove('open'); inp.value = k[2]; grow(); inp.focus(); }]])); });
    });
  }
  var nav = el('div', 'snav');
  [['المشاريع', IC2.proj, openProjects], ['الآثار', IC2.art, openArtifacts], ['المهارات', IC2.skill, openSkills], ['الموصّلات', IC2.conn, function () { drawer(false); openConn(); }]].forEach(function (x) { var b = ibtn(x[1], x[0]); b.onclick = x[2]; nav.appendChild(b); });
  $('.side').insertBefore(nav, hist);

  var foot = el('div', 'sfoot'), tmp = ibtn(IC.ghost, 'محادثة مؤقتة'), st = ibtn(IC.gear, 'الإعدادات');
  tmp.onclick = function () { tempMode = !tempMode; tmp.classList.toggle('on', tempMode); $('#newchat').click(); drawer(false); };
  foot.appendChild(tmp); foot.appendChild(st); $('.side').appendChild(foot);

  // الإعدادات: أقسام مرتبة، وفي كل قسم صفوف بأدوات تحكم من جنسها (مفتاح، اختيار، قائمة)
  function toggle(on, fn) { var t = el('button', 'tg' + (on ? ' on' : '')); t.type = 'button'; t.setAttribute('role', 'switch'); t.setAttribute('aria-checked', on ? 'true' : 'false'); t.appendChild(el('i')); t.onclick = function () { on = !on; t.classList.toggle('on', on); t.setAttribute('aria-checked', on ? 'true' : 'false'); fn(on); }; return t; }
  function seg(opts, cur, fn) { var w = el('span', 'seg'); opts.forEach(function (o) { var x = el('button', 'ibtn' + (o[1] === cur ? ' on' : ''), o[0]); x.type = 'button'; x.onclick = function () { [].slice.call(w.children).forEach(function (c) { c.classList.remove('on'); }); x.classList.add('on'); fn(o[1]); }; w.appendChild(x); }); return w; }
  function srow(label, node, hint) { var r = el('div', 'srow'), t = el('div', 't'); t.appendChild(el('b', '', label)); if (hint) t.appendChild(el('span', '', hint)); r.appendChild(t); r.appendChild(node); return r; }
  function act(txt, fn) { var b = el('button', 'ibtn', txt); b.type = 'button'; b.onclick = fn; return b; }
  var SECTIONS = [
    ['عام', function (b) {
      b.appendChild(srow('حجم الخط', seg([['صغير', 0.9], ['عادي', 1], ['كبير', 1.15]], zoom, function (v) { zoom = v; col.style.zoom = v; ls('nawa.zoom', String(v)); })));
      var th = ls('dhad.site.theme') || 'auto';
      b.appendChild(srow('السمة', seg([['تلقائي', 'auto'], ['فاتح', 'light'], ['داكن', 'dark']], th, function (v) { if (v === 'auto') { document.documentElement.removeAttribute('data-theme'); try { localStorage.removeItem('dhad.site.theme'); } catch (e) {} } else { document.documentElement.setAttribute('data-theme', v); ls('dhad.site.theme', v); } })));
      b.appendChild(srow('الإرسال بمفتاح Enter', toggle(SET.enter !== false, function (v) { SET.enter = v; saveSet(); }), 'وإلا فبالزر، ويكون Enter سطرًا جديدًا'));
      b.appendChild(srow('إظهار المسار تلقائيًا', toggle(!!SET.autotrace, function (v) { SET.autotrace = v; saveSet(); }), 'يفتح خطوات المحركات تحت كل إجابة'));
    }],
    ['الذاكرة', function (b) {
      var nm = convs.filter(function (c) { return !c.temp; }).length, nf = (JSON.parse(ls('nawa.linkNames') || '[]')).length;
      b.appendChild(srow('المحادثات المحفوظة', el('span', 'val', String(nm)), 'تُحفظ في هذا المتصفح وحده'));
      b.appendChild(srow('الملفات المربوطة', el('span', 'val', String(Object.keys(linked).length || nf)), 'مراجع لا نسخ؛ يُقرأ الملف عند الحاجة'));
      b.appendChild(srow('الآثار المحفوظة', el('span', 'val', String(artifactsList().length)), 'برامج وُلّفت وتحقق منها'));
      b.appendChild(srow('نسيان كل شيء', act('نسيان', function () { if (!confirm('مسح المحادثات والمشاريع وسياق الجلسة؟')) return; convs = []; projects = []; curProj = ''; saveConvs(); saveProj(); $('#newchat').click(); SECTIONS[1][1](b2()); })));
    }],
    ['الموصّلات', function (b) {
      b.appendChild(srow('ربط مجلد أو ملفات', act('فتح', function () { sov.classList.remove('open'); openConn(); }), 'يبقى الوصول إلى مكانها دون نسخها هنا'));
      b.appendChild(srow('إزالة كل الروابط', act('إزالة', function () { if (!confirm('إزالة كل الملفات المربوطة؟')) return; Object.keys(docs).forEach(function (k) { if (docs[k].mode === 'link') removeDoc(k); }); try { localStorage.removeItem('nawa.linkNames'); } catch (e) {} dbDo('readwrite', function (x) { return x.clear(); }, 'handles'); })));
    }],
    ['البيانات', function (b) {
      b.appendChild(srow('تصدير كل المحادثات', act('تصدير', function () {
        var out = []; convs.forEach(function (c) { out.push('# ' + c.title, ''); c.msgs.forEach(function (m) { out.push((m.role === 'u' ? '**أنا:** ' : '**نواة:** ') + (m.text || m.txt || ''), ''); }); });
        var bl = new Blob([out.join('\n')], { type: 'text/markdown;charset=utf-8' }), a = document.createElement('a'); a.href = URL.createObjectURL(bl); a.download = 'كل-محادثات-نواة.md'; document.body.appendChild(a); a.click(); a.remove();
      })));
      b.appendChild(srow('مسح كل المحادثات', act('مسح', function () { if (!confirm('مسح كل المحادثات المحفوظة؟')) return; convs = []; saveConvs(); $('#newchat').click(); })));
    }],
    ['الاختصارات', function (b) {
      [['Ctrl+K', 'محادثة جديدة'], ['/', 'الانتقال إلى الكتابة'], ['↑', 'تعديل آخر رسالة'], ['Esc', 'إغلاق']].forEach(function (k) { var v = el('kbd', '', k[0]); b.appendChild(srow(k[1], v)); });
    }]
  ];
  var sov = el('div', 'ov'), sd = el('div', 'dlg sets'); sov.id = 'sov'; sd.setAttribute('role', 'dialog'); sd.setAttribute('aria-modal', 'true');
  sd.innerHTML = '<header><h2>الإعدادات</h2><button class="ibtn" id="sclose">إغلاق</button></header><div class="stabs"></div><div class="body sbody"></div>';
  sov.appendChild(sd); document.body.appendChild(sov);
  function b2() { var b = sd.querySelector('.sbody'); b.innerHTML = ''; return b; }
  function showSection(i) {
    var tabs = sd.querySelector('.stabs'); tabs.innerHTML = '';
    SECTIONS.forEach(function (sx, k) { var t = el('button', k === i ? 'on' : '', sx[0]); t.type = 'button'; t.onclick = function () { showSection(k); }; tabs.appendChild(t); });
    SECTIONS[i][1](b2());
  }
  st.onclick = function () { showSection(0); sov.classList.add('open'); drawer(false); };
  sd.querySelector('#sclose').onclick = function () { sov.classList.remove('open'); };
  sov.onclick = function (e) { if (e.target === sov) sov.classList.remove('open'); };
  // Enter يرسل أو يسطّر بحسب الإعداد؛ والمشروع النشط يضم المحادثة الجديدة
  inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.shiftKey && SET.enter === false) { e.stopImmediatePropagation(); } }, true);

  // ===== نطاق البحث (أونلاين/أوفلاين/الاثنان) في صف الكتابة =====
  function modeName() { var on = SRC.wiki || (SRC.github && repos.length), off = SRC.files; if (navigator.onLine === false) return 'أوفلاين'; return on && off ? 'الاثنان' : on ? 'أونلاين' : off ? 'أوفلاين' : 'الموقع فقط'; }
  var pill = el('button', 'cbtn modepill'); pill.type = 'button'; pill.setAttribute('aria-label', 'نطاق البحث');
  function paintPill() { pill.innerHTML = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg><span></span>'; pill.lastChild.textContent = modeName(); }
  var pm = el('div', 'menu pmenu'); pm.id = 'pmenu';
  function buildPM() {
    pm.innerHTML = '';
    [['الاثنان', { files: true, wiki: true, github: true }], ['أونلاين', { files: false, wiki: true, github: true }], ['أوفلاين', { files: true, wiki: false, github: false }]].forEach(function (m) {
      var b = el('button', modeName() === m[0] ? 'on' : '', m[0]); b.type = 'button'; b.onclick = function (e) { e.stopPropagation(); SRC = { files: m[1].files, wiki: m[1].wiki, github: m[1].github }; saveSrc(); lastSel = null; paintPill(); buildPM(); }; pm.appendChild(b);
    });
    pm.appendChild(el('hr'));
    [['files', 'ملفاتي المربوطة'], ['wiki', 'ويكيبيديا العربية'], ['github', 'مستودعات GitHub']].forEach(function (s2) {
      var r = el('label', 'src'), c = el('input'); c.type = 'checkbox'; c.checked = !!SRC[s2[0]]; c.onchange = function () { SRC[s2[0]] = c.checked; saveSrc(); lastSel = null; paintPill(); buildPM(); }; r.appendChild(c); r.appendChild(el('span', '', s2[1])); r.onclick = function (e) { e.stopPropagation(); }; pm.appendChild(r);
    });
  }
  var pw = el('div'); pw.style.position = 'relative'; pw.appendChild(pill); pw.appendChild(pm);
  $('.crow').insertBefore(pw, $('.crow .sp'));
  pill.onclick = function (e) { e.stopPropagation(); buildPM(); pm.classList.toggle('open'); menu.classList.remove('open'); };
  document.addEventListener('click', function () { pm.classList.remove('open'); });
  window.addEventListener('online', paintPill); window.addEventListener('offline', paintPill); paintPill();

  // ===== شاشة الموصّلات: عامة وخاصة وتطبيقات مساعدة =====
  function crow(name, desc, node) { var r = el('div', 'crow2'), t = el('div', 't'); t.appendChild(el('b', '', name)); if (desc) t.appendChild(el('span', '', desc)); r.appendChild(t); if (node) r.appendChild(node); return r; }
  function cbtn2(txt, fn, off) { var b = el('button', 'ibtn', txt); b.type = 'button'; if (off) b.disabled = true; else b.onclick = fn; return b; }
  function renderConnectors() {
    var g = $('#cgrid'); g.innerHTML = '';
    function sec(title) { g.appendChild(el('h4', 'csec', title)); }
    sec('عامة');
    g.appendChild(crow('ويكيبيديا العربية', 'بحث في مقالاتها وقت السؤال دون تنزيل شيء', toggle(!!SRC.wiki, function (v) { SRC.wiki = v; saveSrc(); lastSel = null; paintPill(); })));
    sec('خاصة');
    g.appendChild(crow('مجلد على الجهاز', 'مرجع إلى مكانه: لا نسخ ولا فهرسة، ويُقرأ الملف عند الحاجة', cbtn2('ربط', pickDir)));
    g.appendChild(crow('ملفات من الجهاز', 'تُربط مراجع لا نسخًا', cbtn2('ربط', function () { fileMode = 'link'; $('#fileIn').click(); })));
    sec('تطبيقات مساعدة');
    var gh = crow('GitHub', repos.length ? repos.join('، ') : 'مستودعات عامة: تُجلب ملفاتها وقت السؤال', cbtn2('إضافة مستودع', function () {
      var v = prompt('اسم المستودع بصيغة المالك/المستودع'); if (!v) return; v = v.trim().replace(/^https?:\/\/github\.com\//, '').replace(/\.git$/, '').replace(/\/$/, '');
      if (!/^[\w.-]+\/[\w.-]+$/.test(v)) { alert('الصيغة: المالك/المستودع'); return; }
      if (repos.indexOf(v) < 0) repos.push(v); SRC.github = true; saveSrc(); lastSel = null; paintPill(); renderConnectors();
    }));
    g.appendChild(gh);
    repos.forEach(function (rp) { g.appendChild(crow(rp, 'مستودع مربوط', cbtn2('إزالة', function () { repos = repos.filter(function (x) { return x !== rp; }); delete treeCache[rp]; saveSrc(); lastSel = null; paintPill(); renderConnectors(); }))); });
  }

  // ===== تثبيت التطبيق =====
  var deferred = null, ib = $('#install');
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; ib.hidden = false; });
  window.addEventListener('appinstalled', function () { ib.hidden = true; deferred = null; });
  ib.onclick = function () { if (!deferred) return; deferred.prompt(); deferred.userChoice.then(function () { deferred = null; ib.hidden = true; }); };
  // روابط من صفحات نواة الأخرى: ?q= يملأ الصندوق، ?connectors=1 يفتح الموصّلات
  try {
    var qp = new URLSearchParams(location.search);
    if (qp.get('q')) { inp.value = qp.get('q'); grow(); inp.focus(); }
    if (qp.get('connectors')) { openConn(); }
    if (qp.get('q') || qp.get('connectors')) history.replaceState(null, '', location.pathname);
  } catch (e) {}

  // ===== حزمة مطابقة واجهة المحادثة (docs/parity/claude.spec.json) =====
  (function () {
    var wsEl = $('.ws'), body = document.body, crowEl = $('.crow');
    function ic(p) { return '<svg viewBox="0 0 24 24">' + p + '</svg>'; }
    var I = {
      copy: IC.copy,
      check: ic('<path d="M5 12.5l4.5 4.5L19 7"/>'),
      share: ic('<path d="M12 15V4m0 0L8 8m4-4 4 4M5 13v6a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-6"/>'),
      mic: ic('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>'),
      model: ic('<path d="M13 3 5 13h6l-1 8 8-10h-6z"/>'),
      side: ic('<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/>'),
      globe: ic('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>'),
      deep: ic('<circle cx="11" cy="11" r="6"/><path d="m20 20-4.2-4.2M11 8v6M8 11h6"/>'),
      conn: IC2.conn
    };
    function clone(x) { return JSON.parse(JSON.stringify(x)); }
    function toast(t) { var n = el('div', 'xtoast', t); n.setAttribute('role', 'status'); body.appendChild(n); setTimeout(function () { n.remove(); }, 1800); }
    function download(name, text) { var bl = new Blob([text], { type: 'text/markdown;charset=utf-8' }), a = document.createElement('a'); a.href = URL.createObjectURL(bl); a.download = name; body.appendChild(a); a.click(); a.remove(); }
    function convText(c) { var out = ['# ' + c.title, '']; c.msgs.forEach(function (m) { if (m.notice) return; out.push((m.role === 'u' ? '**أنا:** ' : '**نواة:** ') + (m.text || m.txt || (m.res && m.res['رد']) || ''), ''); }); return out.join('\n'); }

    // ---- الترحيب وحالة الشاشة الفارغة ----
    function greetText() { var h = new Date().getHours(), n = (ls('nawa.name') || '').trim(); return (h < 12 ? 'صباح الخير' : 'مساء الخير') + (n ? '، ' + n : ''); }
    PX.greetText = greetText;
    var h1 = $('#hero h1'); if (h1) h1.textContent = greetText();

    // ---- زر طي الشريط الجانبي ----
    var sbt = el('button', 'sbtoggle'); sbt.type = 'button'; sbt.innerHTML = I.side; wsEl.insertBefore(sbt, wsEl.firstChild);
    function paintSide() { var off = body.classList.contains('noside'), t = off ? 'إظهار الشريط الجانبي' : 'إخفاء الشريط الجانبي'; sbt.setAttribute('aria-label', t); sbt.title = t; sbt.setAttribute('aria-expanded', off ? 'false' : 'true'); }
    function setSide(off) { body.classList.toggle('noside', off); ls('nawa.side', off ? '0' : '1'); paintSide(); }
    sbt.onclick = function () { setSide(!body.classList.contains('noside')); };
    if (ls('nawa.side') === '0') body.classList.add('noside'); paintSide();

    // ---- اختصارات لوحة المفاتيح ----
    function focusSearch() { if (body.classList.contains('noside')) setSide(false); if (innerWidth < 861) drawer(true); var si = $('.hsearch'); if (si) { si.focus(); if (si.select) si.select(); } }
    window.addEventListener('keydown', function (e) {
      if (!(e.ctrlKey || e.metaKey)) return;
      var k = (e.key || '').toLowerCase(), c = e.code;
      if (e.shiftKey && (c === 'KeyO' || k === 'o')) { e.preventDefault(); e.stopImmediatePropagation(); $('#newchat').click(); drawer(false); }
      else if (e.shiftKey && (c === 'KeyS' || k === 's')) { e.preventDefault(); e.stopImmediatePropagation(); setSide(!body.classList.contains('noside')); }
      else if (!e.shiftKey && (c === 'KeyK' || k === 'k')) { e.preventDefault(); e.stopImmediatePropagation(); focusSearch(); }
    }, true);

    // ---- إتاحة: منطقة حيّة ----
    col.setAttribute('role', 'log'); col.setAttribute('aria-live', 'polite');

    // ---- النوافذ المنبثقة الصغيرة ----
    var pop = null;
    function closePop() { if (pop) { pop.remove(); pop = null; } }
    function openPop(anchor, items) {
      closePop(); var m = el('div', 'menu open xpop'); m.setAttribute('role', 'menu');
      items.forEach(function (it) {
        if (it === '-') { m.appendChild(el('hr')); return; }
        var b = el('button', it.on ? 'on' : ''); b.type = 'button'; b.setAttribute('role', it.check ? 'menuitemcheckbox' : 'menuitem');
        if (it.check) b.setAttribute('aria-checked', it.on ? 'true' : 'false');
        b.innerHTML = (it.icon || '') + '<span></span>'; b.lastChild.textContent = it.label;
        b.onclick = function (e) { e.stopPropagation(); closePop(); it.fn(); }; m.appendChild(b);
      });
      body.appendChild(m);
      var r = anchor.getBoundingClientRect(), mw = m.offsetWidth, mh = m.offsetHeight;
      var left = Math.max(8, Math.min(r.right - mw, innerWidth - mw - 8)), up = r.bottom + mh + 12 > innerHeight && r.top > mh + 12;
      m.style.bottom = 'auto'; m.style.right = 'auto';
      m.style.left = (window.scrollX + left) + 'px'; m.style.top = (window.scrollY + (up ? r.top - mh - 6 : r.bottom + 6)) + 'px';
      pop = m; var f = m.querySelector('button'); if (f) f.focus();
    }
    document.addEventListener('click', closePop);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closePop(); });

    // ---- التحكم بحالة الإرسال: النموذج والبحث ----
    var tier = ls('nawa.tier') || 'auto', deep = false, hint = '', curHint = '';
    window.NawaTier = function () { return deep ? 'deep' : (tier === 'auto' ? '' : tier); };
    function webOn() { return !!(SRC.wiki || SRC.github); }
    var mb = el('button', 'cbtn modelbtn'); mb.type = 'button'; mb.setAttribute('aria-label', 'اختيار النموذج'); mb.title = 'اختيار النموذج';
    function paintModel() { mb.innerHTML = I.model + '<span></span>'; mb.lastChild.textContent = deep || tier === 'deep' ? 'متعمّق' : tier === 'fast' ? 'سريع' : 'تلقائي'; }
    mb.onclick = function (e) {
      e.stopPropagation();
      function pick(v) { return function () { tier = v; ls('nawa.tier', v); paintModel(); }; }
      openPop(mb, [{ label: 'تلقائي', check: true, on: tier === 'auto', fn: pick('auto') }, { label: 'سريع', check: true, on: tier === 'fast', fn: pick('fast') }, { label: 'متعمّق', check: true, on: tier === 'deep', fn: pick('deep') }]);
    };
    crowEl.insertBefore(mb, send); paintModel();

    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SR) {
      var mic = el('button', 'cbtn mic'); mic.type = 'button'; mic.setAttribute('aria-label', 'إملاء صوتي'); mic.title = 'إملاء صوتي'; mic.innerHTML = I.mic;
      var rec = null, micOn = false;
      mic.onclick = function () {
        if (micOn && rec) { try { rec.stop(); } catch (e) {} return; }
        try {
          rec = new SR(); rec.lang = 'ar-SA'; rec.interimResults = true; rec.continuous = true; var base = inp.value ? inp.value + ' ' : '';
          rec.onresult = function (ev) { var s = ''; for (var i = 0; i < ev.results.length; i++) s += ev.results[i][0].transcript; inp.value = base + s; grow(); };
          rec.onend = rec.onerror = function () { micOn = false; mic.classList.remove('on'); };
          rec.start(); micOn = true; mic.classList.add('on');
        } catch (e) { micOn = false; mic.classList.remove('on'); }
      };
      crowEl.insertBefore(mic, send);
    }

    // ---- قائمة + : بحث الويب والبحث المعمّق والموصّلات ----
    function mitem(icon, label, check, fn) { var b = el('button'); b.type = 'button'; b.setAttribute('role', check ? 'menuitemcheckbox' : 'menuitem'); b.innerHTML = icon + '<span></span>'; b.lastChild.textContent = label; b.onclick = fn; return b; }
    var bw = mitem(I.globe, 'بحث الويب', true, function (e) { e.stopPropagation(); var on = !webOn(); SRC.wiki = on; SRC.github = on; saveSrc(); lastSel = null; paintPill(); paintMenu(); });
    var bd2 = mitem(I.deep, 'بحث معمّق', true, function (e) { e.stopPropagation(); deep = !deep; paintModel(); paintMenu(); });
    var bc = mitem(I.conn, 'الموصّلات', false, function () { openConn(); });
    menu.appendChild(el('hr')); menu.appendChild(bw); menu.appendChild(bd2); menu.appendChild(bc);
    function paintMenu() { bw.setAttribute('aria-checked', webOn() ? 'true' : 'false'); bd2.setAttribute('aria-checked', deep ? 'true' : 'false'); }
    $('#plus').addEventListener('click', paintMenu); paintMenu();

    // ---- طبقة إفلات الملفات ----
    var dz = el('div', 'dropzone'); dz.setAttribute('aria-hidden', 'true'); dz.appendChild(el('div', 'dzin', 'أفلت الملفات هنا')); body.appendChild(dz);
    function hasFiles(e) { var dt = e.dataTransfer; if (!dt) return false; var t = dt.types ? [].slice.call(dt.types) : []; return t.indexOf('Files') >= 0 || !!(dt.items && dt.items.length); }
    window.addEventListener('dragenter', function (e) { if (hasFiles(e)) dz.classList.add('show'); }, true);
    window.addEventListener('dragleave', function (e) { if (!e.relatedTarget) dz.classList.remove('show'); }, true);
    ['drop', 'dragend'].forEach(function (t) { window.addEventListener(t, function () { dz.classList.remove('show'); }, true); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') dz.classList.remove('show'); });

    // ---- تعليمات النظام الإضافية ----
    PX.sys = function () {
      var s = '', cu = (ls('nawa.custom') || '').trim(), n = (ls('nawa.name') || '').trim();
      if (n) s += '\n\nاسم المستخدم: ' + n + '.';
      if (cu) s += '\n\nتعليمات المستخدم المخصصة (التزم بها ما لم تتعارض مع الدقة والأمانة):\n' + cu.slice(0, 1500);
      if (curHint) s += '\n\nتوجيه لهذا الرد: ' + curHint;
      if (deep) s += '\n\nوضع البحث المعمّق: استعمل الأدوات المتاحة بتوسّع، وقارن المصادر، وميّز المثبت من المرجَّح، وقدّم إجابة منظمة.';
      return s;
    };
    PX.go = function () { curHint = hint; hint = ''; if (PX.turnStart) PX.turnStart(); };

    // ---- رسالة المستخدم: نسخ وتعديل في مكانها ----
    PX.msgx = function (d, role, idx, tx) {
      if (role !== 'u' || idx === undefined) return;
      var cb = el('button', 'mcopy'); cb.type = 'button'; cb.innerHTML = I.copy; cb.title = 'نسخ الرسالة'; cb.setAttribute('aria-label', 'نسخ الرسالة');
      cb.onclick = function () { copyText(tx.textContent).then(function () { cb.innerHTML = I.check; setTimeout(function () { cb.innerHTML = I.copy; }, 1200); }, function () {}); };
      d.appendChild(cb);
    };
    PX.edit = function (idx, text) {
      var d = col.querySelector('.msg.u[data-i="' + idx + '"]'); if (!d) return false;
      if (d.classList.contains('editing')) return true;
      var tx = d.querySelector('.tx'), old = tx.textContent; d.classList.add('editing'); tx.textContent = '';
      var ta = el('textarea', 'einp'); ta.value = text; ta.rows = Math.min(8, Math.max(2, String(text).split('\n').length)); ta.setAttribute('aria-label', 'تعديل الرسالة');
      var row = el('div', 'erow'), ok = el('button', 'ibtn on', 'حفظ وإرسال'), no = el('button', 'ibtn', 'إلغاء'); ok.type = no.type = 'button';
      function submit() { var v = ta.value.trim(); if (!v || busyAsk) return; editIdx = idx; inp.value = v; go(); }
      function cancel() { d.classList.remove('editing'); tx.textContent = old; }
      ok.onclick = submit; no.onclick = cancel;
      ta.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancel(); } };
      row.appendChild(ok); row.appendChild(no); tx.appendChild(ta); tx.appendChild(row); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length);
      return true;
    };

    // ---- الإصدارات: كل تعديل أو إعادة يحفظ فرعًا يُتنقَّل بينه ----
    PX.beforeTrunc = function (at) {
      var c = curConv; if (!c) return; c.vers = c.vers || {};
      Object.keys(c.vers).forEach(function (k) { if (Number(k) > at) delete c.vers[k]; });
      var V = c.vers[at], snap = clone(c.msgs.slice(at));
      if (!V) { V = { list: [snap], cur: 0 }; c.vers[at] = V; } else { V.list[V.cur] = snap; }
      V.list.push(null); V.cur = V.list.length - 1;
    };
    function addVnav(idx) {
      var c = curConv, V = c && c.vers && c.vers[idx]; if (!V) return;
      var d = col.querySelector('.msg.u[data-i="' + idx + '"]'); if (!d) return;
      var n = d.querySelector('.vnav'); if (!n) { n = el('div', 'vnav'); n.setAttribute('dir', 'ltr'); d.appendChild(n); }
      n.innerHTML = '';
      var pv = el('button', '', '‹'), nx = el('button', '', '›'), tx = el('span', '', (V.cur + 1) + '/' + V.list.length);
      pv.type = nx.type = 'button'; pv.setAttribute('aria-label', 'الإصدار السابق'); nx.setAttribute('aria-label', 'الإصدار التالي');
      pv.disabled = V.cur === 0; nx.disabled = V.cur === V.list.length - 1;
      pv.onclick = function () { navV(idx, V.cur - 1); }; nx.onclick = function () { navV(idx, V.cur + 1); };
      n.appendChild(pv); n.appendChild(tx); n.appendChild(nx);
    }
    function navV(at, to) {
      var c = curConv, V = c && c.vers && c.vers[at]; if (!V || busyAsk || to < 0 || to >= V.list.length || to === V.cur) return;
      V.list[V.cur] = clone(c.msgs.slice(at)); c.msgs.length = at;
      clone(V.list[to]).forEach(function (m) { c.msgs.push(m); }); V.cur = to; saveConvs(); openConv(c);
    }
    PX.afterUser = function (idx) { addVnav(idx); };

    // ---- إعادة المحاولة بخيارات ----
    PX.retry = function (rt, e, t, uidx) {
      e.stopPropagation();
      function run(h) { return function () { if (busyAsk) return; hint = h; editIdx = uidx; inp.value = t; go(); }; }
      openPop(rt, [{ label: 'إعادة المحاولة', icon: IC.retry, fn: run('') }, { label: 'أطول وأكثر تفصيلًا', fn: run('أجب هذه المرة بتفصيل أوسع مع أمثلة.') }, { label: 'أقصر وأكثر اختصارًا', fn: run('أجب هذه المرة بإيجاز شديد.') }]);
    };

    // ---- رأس المحادثة: العنوان والمشاركة ----
    var shared = null;
    var chead = el('div', 'chead'); chead.id = 'chead'; chead.hidden = true;
    var ct = el('button', 'ctitle'); ct.type = 'button'; ct.id = 'ctitle'; ct.setAttribute('aria-haspopup', 'menu');
    var shb = el('button', 'ibtn cshare'); shb.type = 'button'; shb.innerHTML = I.share + '<span></span>'; shb.lastChild.textContent = 'مشاركة'; shb.setAttribute('aria-label', 'مشاركة');
    chead.appendChild(ct); chead.appendChild(el('span', 'sp')); chead.appendChild(shb); wsEl.insertBefore(chead, $('#scroll'));
    function sync() {
      var c = curConv, has = !!(c && c.msgs && c.msgs.length) || !!shared;
      chead.hidden = !has; if (has) ct.textContent = shared ? shared.t : c.title;
      var tb = wsEl.querySelector('.tempbadge');
      if (tempMode && !tb) wsEl.appendChild(el('div', 'tempbadge', 'محادثة مؤقتة — لا تُحفظ')); else if (!tempMode && tb) tb.remove();
      tmp.setAttribute('aria-pressed', tempMode ? 'true' : 'false');
      if (c && c.vers) Object.keys(c.vers).forEach(function (k) { addVnav(Number(k)); });
    }
    var syncQ = 0;
    PX.sync = function () { if (!syncQ) syncQ = requestAnimationFrame(function () { syncQ = 0; sync(); }); };
    new MutationObserver(PX.sync).observe(col, { childList: true });
    ct.onclick = function (e) {
      e.stopPropagation(); if (shared || !curConv) return; var c = curConv;
      openPop(ct, [
        { label: 'إعادة تسمية', fn: function () { var n = prompt('اسم المحادثة', c.title); if (n && n.trim()) { c.title = n.trim().slice(0, 60); saveConvs(); renderHist(); PX.sync(); } } },
        { label: c.pin ? 'إلغاء التثبيت' : 'تثبيت', fn: function () { c.pin = !c.pin; saveConvs(); renderHist(); } },
        { label: 'تصدير', fn: function () { download(c.title + '.md', convText(c)); } }, '-',
        { label: 'حذف', fn: function () { if (!confirm('حذف هذه المحادثة؟')) return; convs = convs.filter(function (x) { return x !== c; }); saveConvs(); $('#newchat').click(); } }
      ]);
    };
    // المشاركة: لقطة نصية مضغوطة في الرابط نفسه، وتُقرأ في صفحة للقراءة فقط
    function b64(bytes) { var s = ''; for (var i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
    function unb64(s) { s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '='; var bin = atob(s), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; }
    async function encode(obj) {
      var bytes = new TextEncoder().encode(JSON.stringify(obj)), g = 'p';
      try { if (window.CompressionStream) { bytes = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()); g = 'g'; } } catch (e) { g = 'p'; }
      return g + b64(bytes);
    }
    async function decode(code) {
      var bytes = unb64(code.slice(1));
      if (code.charAt(0) === 'g') bytes = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
      return JSON.parse(new TextDecoder().decode(bytes));
    }
    shb.onclick = async function () {
      if (shared) { history.replaceState(null, '', location.pathname); shared = null; body.classList.remove('sharedview'); shb.lastChild.textContent = 'مشاركة'; shb.setAttribute('aria-label', 'مشاركة'); $('#newchat').click(); return; }
      var c = curConv; if (!c) return;
      var data = { t: c.title, m: c.msgs.filter(function (m) { return !m.notice; }).map(function (m) { return { r: m.role, x: String(m.role === 'u' ? m.text : (m.txt || (m.res && m.res['رد']) || m.text || '')).slice(0, 6000) }; }) };
      var link = location.origin + '/nawa/#s=' + await encode(data);
      if (link.length > 7500) { download(c.title + '.md', convText(c)); toast('المحادثة طويلة؛ نُزّلت ملفًا'); return; }
      try { await navigator.clipboard.writeText(link); toast('نُسخ رابط المحادثة'); } catch (e) { prompt('رابط المحادثة', link); }
    };
    async function loadShared() {
      var m = /^#s=(.+)$/.exec(location.hash); if (!m) return;
      try {
        var d = await decode(m[1]); shared = { t: String(d.t || 'محادثة'), m: d.m || [] };
        hideHero(); curConv = null; col.innerHTML = ''; body.classList.add('sharedview');
        shared.m.forEach(function (x) { if (x.r === 'u') msg('u', String(x.x)); else msg('a', rich(String(x.x))); });
        shb.lastChild.textContent = 'محادثة جديدة'; shb.setAttribute('aria-label', 'محادثة جديدة'); PX.sync();
      } catch (e) { shared = null; }
    }
    loadShared();

    // ---- قائمة الحساب أسفل الشريط ----
    var ub = el('button', 'userbtn'); ub.type = 'button'; ub.setAttribute('aria-label', 'حسابي'); ub.setAttribute('aria-haspopup', 'menu');
    function paintUser() { var n = (ls('nawa.name') || '').trim(); ub.innerHTML = '<i class="uav"></i><span></span>'; ub.firstChild.textContent = n ? n.charAt(0) : 'أ'; ub.lastChild.textContent = n || 'حسابي'; }
    paintUser(); foot.appendChild(ub);
    function exportAll() { var out = []; convs.forEach(function (c) { out.push(convText(c), ''); }); download('كل-محادثات-نواة.md', out.join('\n')); }
    function wipeAll() { if (!confirm('حذف كل المحادثات والمشاريع والتعليمات المخصصة؟')) return; convs = []; projects = []; curProj = ''; saveConvs(); saveProj(); try { localStorage.removeItem('nawa.custom'); localStorage.removeItem('nawa.name'); } catch (e) {} paintUser(); $('#newchat').click(); }
    ub.onclick = function (e) {
      e.stopPropagation();
      openPop(ub, [
        { label: 'الإعدادات', fn: function () { st.click(); } },
        { label: 'الموصّلات', fn: function () { drawer(false); openConn(); } },
        { label: 'الاختصارات', fn: function () { showSection(SECTIONS.length - 1); sov.classList.add('open'); drawer(false); } }, '-',
        { label: 'تغيير الاسم', fn: function () { var n = prompt('اسمك', ls('nawa.name') || ''); if (n !== null) { ls('nawa.name', n.trim().slice(0, 30)); paintUser(); var hh = $('#hero h1'); if (hh) hh.textContent = greetText(); } } },
        { label: 'تصدير بياناتي', fn: exportAll }
      ]);
    };

    // ---- صلاحيات الأدوات ----
    var PERM = [['diacritize', 'التشكيل'], ['fiqh_search', 'البحث في الفقه'], ['morph_analyze', 'التحليل الصرفي'], ['quran_lookup', 'نص المصحف'], ['library_search', 'البحث في المكتبة'], ['wikipedia', 'ويكيبيديا'], ['github', 'مستودعات GitHub'], ['files', 'الملفات']];
    function groupOf(n) { if (/^github_/.test(n)) return 'github'; if (/^(attachments|files)_/.test(n)) return 'files'; return n; }
    function permLabel(g) { for (var i = 0; i < PERM.length; i++) if (PERM[i][0] === g) return PERM[i][1]; return g; }
    function permRows(host, mk) {
      PERM.forEach(function (p) {
        var cur2 = (SET.perm && SET.perm[p[0]]) || 'allow';
        host.appendChild(mk(p[1], seg([['دائمًا', 'allow'], ['اسأل', 'ask'], ['ارفض', 'deny']], cur2, function (v) { SET.perm = SET.perm || {}; SET.perm[p[0]] = v; saveSet(); })));
      });
    }
    var rt0 = runTool;
    runTool = async function (name, a) {
      var g = groupOf(name), m = (SET.perm && SET.perm[g]) || 'allow';
      if (m === 'deny') return 'عطّل المستخدم هذه الأداة (' + permLabel(g) + ').';
      if (m === 'ask' && !confirm('السماح لنواة باستخدام: ' + permLabel(g) + '؟')) return 'رفض المستخدم استخدام هذه الأداة.';
      return rt0(name, a);
    };

    // ---- الموصّلات: حالة الاتصال والمفاتيح والصلاحيات ----
    function linkedCount() { return Object.keys(docs).filter(function (k) { return docs[k].mode === 'link'; }).length; }
    var rc0 = renderConnectors;
    renderConnectors = function () {
      rc0(); var g = $('#cgrid');
      [].slice.call(g.querySelectorAll('.crow2')).forEach(function (r) {
        var b = r.querySelector('b'), t = r.querySelector('.t'), s = b ? b.textContent : '', stt = '', sw = null;
        if (/ويكيبيديا/.test(s)) stt = SRC.wiki ? 'مفعّل' : 'معطّل';
        else if (s === 'GitHub') { stt = repos.length ? 'متصل' : 'غير متصل'; sw = toggle(!!SRC.github, function (v) { SRC.github = v; saveSrc(); lastSel = null; paintPill(); paintMenu(); }); }
        else if (/^مجلد/.test(s)) { stt = linkedCount() ? 'متصل' : 'غير متصل'; sw = toggle(!!SRC.files, function (v) { SRC.files = v; saveSrc(); lastSel = null; paintPill(); }); }
        if (stt && t) t.appendChild(el('em', 'cstat' + (stt === 'متصل' || stt === 'مفعّل' ? ' ok' : ''), stt));
        if (sw) r.insertBefore(sw, r.children[1] || null);
      });
      g.appendChild(el('h4', 'csec', 'صلاحيات الأدوات')); permRows(g, function (l, n) { return crow(l, '', n); });
    };

    // ---- الإعدادات: أقسام جديدة وصفوف في «عام» ----
    var s0 = SECTIONS[0][1];
    SECTIONS[0][1] = function (b) {
      s0(b);
      var nm = el('input', 'sinp'); nm.type = 'text'; nm.value = ls('nawa.name') || ''; nm.setAttribute('aria-label', 'الاسم'); nm.oninput = function () { ls('nawa.name', nm.value.trim().slice(0, 30)); paintUser(); var hh = $('#hero h1'); if (hh) hh.textContent = greetText(); };
      b.insertBefore(srow('الاسم', nm), b.firstChild);
      var w = el('div', 'srow col'), ta = el('textarea', 'sinp cinst'); w.appendChild(el('b', '', 'تعليمات مخصصة')); ta.value = ls('nawa.custom') || ''; ta.setAttribute('aria-label', 'تعليمات مخصصة'); ta.oninput = function () { ls('nawa.custom', ta.value); }; w.appendChild(ta);
      b.insertBefore(w, b.children[1] || null);
      b.appendChild(srow('تصدير بياناتي', act('تصدير', exportAll)));
      b.appendChild(srow('حذف كل بياناتي', act('حذف', function () { wipeAll(); showSection(0); })));
    };
    function usage() { var u; try { u = JSON.parse(ls('nawa.usage') || '{}'); } catch (e) { u = {}; } var d = new Date().toISOString().slice(0, 10); return u.d === d ? u : { d: d, n: 0 }; }
    var f0 = window.fetch;
    window.fetch = function (u) { try { if (String(u).indexOf('/api/chat') >= 0 && String(u).indexOf('check') < 0) { var x = usage(); x.n++; ls('nawa.usage', JSON.stringify(x)); } } catch (e) {} return f0.apply(this, arguments); };
    function secCaps(b) {
      b.appendChild(srow('بحث الويب', toggle(webOn(), function (v) { SRC.wiki = v; SRC.github = v; saveSrc(); lastSel = null; paintPill(); paintMenu(); })));
      b.appendChild(srow('الملفات المرفقة والمربوطة', toggle(!!SRC.files, function (v) { SRC.files = v; saveSrc(); lastSel = null; paintPill(); })));
      b.appendChild(srow('البحث المعمّق', toggle(deep, function (v) { deep = v; paintModel(); paintMenu(); })));
      b.appendChild(el('h4', 'csec', 'صلاحيات الأدوات')); permRows(b, function (l, n) { return srow(l, n); });
    }
    function secUsage(b) {
      var u = usage(), kb = Math.round(((ls('nawa.convs') || '').length * 2) / 1024);
      b.appendChild(srow('طلبات اليوم', el('span', 'val', u.n + ' من 200')));
      b.appendChild(srow('الحد في الدقيقة', el('span', 'val', '20 طلبًا')));
      b.appendChild(srow('المحادثات المحفوظة', el('span', 'val', String(convs.filter(function (c) { return !c.temp; }).length))));
      b.appendChild(srow('المساحة المستعملة', el('span', 'val', kb + ' ك.بايت')));
    }
    function secKeys(b) {
      [['Ctrl+Shift+O', 'محادثة جديدة'], ['Ctrl+K', 'بحث في المحادثات'], ['Ctrl+Shift+S', 'إظهار الشريط الجانبي أو إخفاؤه'], ['/', 'الانتقال إلى الكتابة'], ['↑', 'تعديل آخر رسالة'], ['Esc', 'إغلاق']].forEach(function (k) { b.appendChild(srow(k[1], el('kbd', '', k[0]))); });
    }
    SECTIONS[SECTIONS.length - 1][1] = secKeys;
    SECTIONS.splice(3, 0, ['القدرات', secCaps]);
    SECTIONS[4][0] = 'البيانات والخصوصية';
    SECTIONS.splice(5, 0, ['الاستخدام والحدود', secUsage]);

    // ---- قناة التتبّع: تسجيل اختياري لدورات المحادثة بغرض المراقبة والتحسين ----
    var TR = { url: 'https://pacucdvobiwcigcuyvbr.supabase.co/rest/v1/nawa_trace', key: 'sb_publishable_VBFe3Sfh3Q7NS1muHs-Uog_67Tn3eo2', t0: 0, tools: [] };
    try { if (/[?&]trace=1\b/.test(location.search)) ls('nawa.trace', '1'); else if (/[?&]trace=0\b/.test(location.search)) ls('nawa.trace', '0'); } catch (e) {}
    function traceOn() { return ls('nawa.trace') === '1'; }
    function sid() { var v = ls('nawa.sid'); if (!v || v.length < 4) { v = 'n' + Math.random().toString(36).slice(2, 12); ls('nawa.sid', v); } return v; }
    function tpost(kind, body) {
      try {
        fetch(TR.url, { method: 'POST', keepalive: true, headers: { apikey: TR.key, Authorization: 'Bearer ' + TR.key, 'Content-Type': 'application/json', Prefer: 'return=minimal' }, body: JSON.stringify({ sid: sid(), kind: kind, body: body }) }).catch(function () {});
      } catch (e) {}
    }
    PX.turnStart = function () { TR.t0 = Date.now(); TR.tools = []; };
    var rt1 = runTool;
    runTool = async function (name, a) {
      var t1 = Date.now(), out;
      try { out = await rt1(name, a); } catch (e) { TR.tools.push({ n: name, ms: Date.now() - t1, err: String(e && e.message || e).slice(0, 120) }); throw e; }
      TR.tools.push({ n: name, a: JSON.stringify(a || {}).slice(0, 160), ms: Date.now() - t1, len: String(out == null ? '' : out).length });
      return out;
    };
    PX.trace = function (q, conv) {
      try {
        if (!traceOn() || !conv || conv.temp) return;
        var m = conv.msgs[conv.msgs.length - 1]; if (!m || m.role !== 'a') return;
        var r = m.res || {}, plan = (r['خطة'] || []).map(function (x) { return { e: x['محرك'], s: x['حالة'], w: x['حالة'] === 'فشل' ? String(x['تفصيل'] || '').slice(0, 60) : undefined }; });
        var body = { q: String(q).slice(0, 1200), a: String(m.txt || m.text || '').slice(0, 2000), route: r['نوع'] || '', conf: r['ثقة'], plan: plan.slice(0, 12), tools: TR.tools.slice(0, 20), ms: TR.t0 ? Date.now() - TR.t0 : 0, tier: (window.NawaTier && window.NawaTier()) || 'auto', n: conv.msgs.length };
        if (m.notice) body.notice = true;
        tpost(m.notice && !r['رد'] ? 'error' : 'turn', body);
      } catch (e) {}
    };
    var us0 = secUsage;
    SECTIONS[5][1] = function (b) {
      us0(b);
      b.appendChild(srow('مشاركة المحادثات لتحسين نواة', toggle(traceOn(), function (v) { ls('nawa.trace', v ? '1' : '0'); })));
    };
    PX.sync();
  })();

  if ('serviceWorker' in navigator) { try { navigator.serviceWorker.register('/nawa/sw.js', { scope: '/nawa/' }); } catch (e) {} }
})();
