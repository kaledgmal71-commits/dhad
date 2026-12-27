// موصّلات نواة وأدواتها (للصفحات الرقيقة): كل موصّل يحمل أداة أو أكثر يطلبها النموذج أثناء الحوار فينفّذها المتصفح.
// الوحدات الثقيلة (الصرف، المشكّل، الفقه، المكتبة) تُحمَّل عند أول استعمال فقط.
(function (root) {
  'use strict';
  var SURAH = 'الفاتحة،البقرة،آل عمران،النساء،المائدة،الأنعام،الأعراف،الأنفال،التوبة،يونس،هود،يوسف،الرعد،إبراهيم،الحجر،النحل،الإسراء،الكهف،مريم،طه،الأنبياء،الحج،المؤمنون،النور،الفرقان،الشعراء،النمل،القصص،العنكبوت،الروم،لقمان،السجدة،الأحزاب،سبأ،فاطر،يس،الصافات،ص،الزمر،غافر،فصلت،الشورى،الزخرف،الدخان،الجاثية،الأحقاف،محمد،الفتح،الحجرات،ق،الذاريات،الطور،النجم،القمر،الرحمن،الواقعة،الحديد،المجادلة،الحشر،الممتحنة،الصف،الجمعة،المنافقون،التغابن،الطلاق،التحريم،الملك،القلم،الحاقة،المعارج،نوح،الجن،المزمل،المدثر،القيامة،الإنسان،المرسلات،النبأ،النازعات،عبس،التكوير،الانفطار،المطففين،الانشقاق،البروج،الطارق،الأعلى،الغاشية،الفجر،البلد،الشمس،الليل،الضحى،الشرح،التين،العلق،القدر،البينة،الزلزلة،العاديات،القارعة،التكاثر،العصر،الهمزة،الفيل،قريش،الماعون،الكوثر،الكافرون،النصر،المسد،الإخلاص،الفلق،الناس'.split('،');
  var LS = 'nawa.conn.v1';
  var loaded = {};
  function script(src) {
    if (!loaded[src]) loaded[src] = new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = function () { delete loaded[src]; no(new Error('load ' + src)); }; document.head.appendChild(s); });
    return loaded[src];
  }
  function jget(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error('http' + r.status); return r.json(); }); }
  var qnorm = function (s) { return (String(s).replace(/[\u064B-\u0670\u0640]/g, '').replace(/[إأآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').match(/[ء-ي]+/g)) || []; };
  var AR = { '٠': 0, '١': 1, '٢': 2, '٣': 3, '٤': 4, '٥': 5, '٦': 6, '٧': 7, '٨': 8, '٩': 9 };
  function num(x) { return Number(String(x).replace(/[٠-٩]/g, function (d) { return AR[d]; })); }

  var quran = null;
  function loadQuran() { return quran ? Promise.resolve(quran) : jget('/assets/quran/quran.json').then(function (d) { return (quran = d); }); }
  function vtext(v) { return (v[1] === 1 && v[0] !== 1 && v[0] !== 9) ? v[2].split(' ').slice(4).join(' ') : v[2]; }
  function fmt(vs) { return vs.map(function (v) { return '﴿' + vtext(v) + '﴾\n— سورة ' + SURAH[v[0] - 1] + '، الآية ' + v[1]; }).join('\n\n'); }
  async function quranLookup(q) {
    var d = await loadQuran(), raw = String(q).replace(/[﴿﴾{}«»"]/g, ' '), toks = qnorm(raw), sn = 0, nm = raw.match(/[0-9٠-٩]+/g);
    var sur = SURAH.map(function (n) { return qnorm(n).join(''); });
    if (/(آية|اية)\s+الكرسي/.test(raw)) return fmt(d.filter(function (x) { return x[0] === 2 && x[1] === 255; }));
    for (var i = 0; i < toks.length && !sn; i++) { var w = toks[i].replace(/^ال/, ''); for (var k = 0; k < sur.length; k++) if (sur[k] === toks[i] || sur[k].replace(/^ال/, '') === w) { if ((i > 0 && toks[i - 1] === 'سوره') || nm) { sn = k + 1; break; } } }
    if (sn) {
      var vs = d.filter(function (x) { return x[0] === sn; });
      if (nm) { var a = num(nm[nm.length - 1]), v = vs.filter(function (x) { return x[1] === a; }); return v.length ? fmt(v) : 'سورة ' + SURAH[sn - 1] + ' فيها ' + vs.length + ' آية.'; }
      return 'سورة ' + SURAH[sn - 1] + ' فيها ' + vs.length + ' آية؛ اطلب آية منها برقمها.';
    }
    var c = toks.filter(function (w) { return w.length > 1; });
    for (var L = c.length; L >= 2; L--) {
      for (var st = 0; st + L <= c.length; st++) {
        var ph = c.slice(st, st + L), hits = [];
        for (var j = 0; j < d.length && hits.length < 5; j++) { var vw = qnorm(d[j][2]); for (var p = 0; p + L <= vw.length; p++) { var ok = true; for (var m = 0; m < L; m++) if (vw[p + m] !== ph[m]) { ok = false; break; } if (ok) { hits.push(d[j]); break; } } }
        if (hits.length && (L >= 3 || toks.length <= 3)) return fmt(hits);
      }
    }
    return 'لا آية مطابقة في المصحف.';
  }

  function snippet(p, ks) {
    var tx = p.text.replace(/\s+/g, ' '), at = 0;
    for (var i = 0; i < ks.length; i++) { var m = new RegExp(ks[i].split('').join('[\\u064B-\\u0652\\u0640]*')).exec(tx); if (m) { at = m.index; break; } }
    var a = Math.max(0, at - 160), b = Math.min(tx.length, a + 560);
    return (a > 0 ? '… ' : '') + tx.slice(a, b).trim() + (b < tx.length ? ' …' : '');
  }
  var wc = {};
  async function wiki(q) {
    var out = [];
    for (var L of ['ar', 'en']) {
      if (L === 'en' && out.length && !/[a-z]{3,}/i.test(q)) break;
      var k = L + ':' + q, host = 'https://' + L + '.wikipedia.org/w/api.php';
      if (!wc[k]) wc[k] = (async function () {
        var sr = await jget(host + '?action=query&list=search&srsearch=' + encodeURIComponent(q) + '&srlimit=3&format=json&origin=*');
        var ids = ((sr.query && sr.query.search) || []).map(function (x) { return x.pageid; }); if (!ids.length) return [];
        var ex = await jget(host + '?action=query&prop=extracts&exintro=1&explaintext=1&exlimit=3&pageids=' + ids.join('|') + '&format=json&origin=*');
        return ids.map(function (id) { var pg = ex.query.pages[id]; return pg && pg.extract ? '[' + pg.title + ' — ' + (L === 'ar' ? 'ويكيبيديا' : 'Wikipedia') + ']\n' + pg.extract.slice(0, 1800) : null; }).filter(Boolean);
      })();
      try { out = out.concat(await wc[k]); } catch (e) { /* */ }
    }
    return out.length ? 'للاستئناس فقط، وليس توثيقًا: تحقّق مما يهمّ ببحث أعمق قبل الجزم.\n\n' + out.slice(0, 4).join('\n\n') : 'لا نتائج في ويكيبيديا لهذه العبارة.';
  }

  // يتحقق أن كل نص بين ﴿ ﴾ موجود في المصحف حرفيًا (بعد توحيد الرسم)؛ يعيد النصوص التي لم تُطابَق
  var corpus = null;
  async function corp() { if (!corpus) { var d = await loadQuran(); corpus = ' ' + d.map(function (v) { return qnorm(v[2]).join(' '); }).join(' ') + ' '; } return corpus; }
  async function checkVerses(text) {
    var segs = (String(text).match(/﴿[^﴾]+﴾/g) || []).map(function (x) { return qnorm(x.slice(1, -1)).join(' '); }).filter(function (x) { return x.split(' ').length >= 2; });
    if (!segs.length) return [];
    var c = await corp();
    return segs.filter(function (g) { return c.indexOf(' ' + g + ' ') < 0 && c.indexOf(g) < 0; });
  }
  // يصحّح الرد قبل عرضه: آية مشوّهة أو مبتورة أو مختلقة تُستبدل بنص أداة المصحف إن استُعملت في هذا الدور، وإلا يُرفع علم؛
  // وكل نص طويل بين « » لا أثر له في نتائج الأدوات يُرفع به العلم. يعيد {text, bad}
  async function verify(text, results) {
    var t = String(text), bad = false, q = (results || []).filter(function (r) { return r.name === 'quran_lookup' && /﴿/.test(r.res); }).map(function (r) { return r.res; }).pop();
    var ms = [], m, re = /﴿[^﴾\n]*(?:﴾|$)/gm;
    while ((m = re.exec(t))) { if (!m[0].length) { re.lastIndex++; continue; } ms.push({ i: m.index, s: m[0] }); }
    var c = ms.length ? await corp() : '';
    for (var k = ms.length - 1; k >= 0; k--) {
      var inner = ms[k].s.replace(/[﴿﴾]/g, ''), g = qnorm(inner).join(' ');
      if (g.split(' ').length < 2 && !/…|\.\.\./.test(inner)) continue;
      var flagged = /…|\.\.\./.test(inner) || (c.indexOf(' ' + g + ' ') < 0 && c.indexOf(g) < 0);
      if (!flagged) continue;
      if (q) t = t.slice(0, ms[k].i) + q + t.slice(ms[k].i + ms[k].s.length); else bad = true;
    }
    var tools = ' ' + (results || []).map(function (r) { return qnorm(r.res).join(' '); }).join(' ') + ' ';
    (t.match(/«[^»\n]{12,}»|"[^"\n]{12,}"|“[^”\n]{12,}”/g) || []).forEach(function (x) { var w = qnorm(x); if (w.length >= 5 && tools.indexOf(w.join(' ')) < 0) bad = true; });
    return { text: t, bad: bad };
  }

  var attached = {};
  var P = function (d, req) { return { type: 'object', properties: d, required: req }; };
  var C = [
    { id: 'library', label: 'مكتبة النصوص', desc: 'كتب وأحاديث وعلل بنصها وموضعها', tool: { name: 'library_search', description: 'بحث حرفي في مكتبة النصوص الموثّقة (كتب وأحاديث وعلل ونحوها) يعيد مقاطع مقتبسة بنصها مع اسم الكتاب والموضع. هو المصدر المقدَّم للتوثيق.', parameters: P({ query: { type: 'string', description: 'عبارة البحث بالعربية' } }, ['query']) }, step: 'يبحث في المكتبة',
      run: async function (a) {
        await script('/assets/nawa.retrieve.js'); var R = root.NawaRetrieve, q = String(a.query || '').trim(); if (!q || !R) return 'لا عبارة بحث.';
        var ps = await Promise.race([R.search(q), new Promise(function (r) { setTimeout(function () { r([]); }, 12000); })]).catch(function () { return []; });
        if (!ps.length) return 'لا مقاطع مطابقة في المكتبة.';
        var ks = R.keyTokens(q); return ps.slice(0, 5).map(function (p) { return '«' + snippet(p, ks) + '»\n— ' + R.cite(p); }).join('\n\n');
      } },
    { id: 'fiqh', label: 'الفقه الشافعي', desc: 'الحاوي والمهذب والتنبيه وغيرها', tool: { name: 'fiqh_search', description: 'بحث في نصوص كتب الفقه الشافعي (الحاوي، المهذب، التنبيه وغيرها) يعيد نصوصًا حرفية بكتابها وجزئها وصفحتها. لا تفتِ من عندك؛ انقل النص ونسبته.', parameters: P({ query: { type: 'string', description: 'المسألة أو عباراتها' } }, ['query']) }, step: 'يبحث في كتب الفقه',
      run: async function (a) {
        await script('/assets/nawa.fiqh.js'); var q = String(a.query || '').trim(); if (!q || !root.NawaFiqh) return 'لا عبارة بحث.';
        var rw = await root.NawaFiqh.run(q); if (!rw.length) return 'لا نصوص مطابقة في كتب الفقه المفهرسة.';
        return rw.map(function (x) { return '«' + x['نص'] + '»\n— ' + x['كتاب'] + ' ج' + x['جزء'] + ' ص' + x['صفحة']; }).join('\n\n');
      } },
    { id: 'quran', label: 'المصحف', desc: 'آية بنصها ومرجعها', tool: { name: 'quran_lookup', description: 'نص آية من المصحف حرفيًا بمرجعها: بالاسم والرقم (سورة البقرة آية 255) أو بإكمال بداية آية. لا تنقل آية من الذاكرة.', parameters: P({ query: { type: 'string', description: 'مرجع الآية أو بدايتها' } }, ['query']) }, step: 'يبحث في المصحف',
      run: function (a) { var q = String(a.query || '').trim(); return q ? quranLookup(q) : 'لا مرجع.'; } },
    { id: 'morph', label: 'الصرف', desc: 'الجذر والوزن والباب لكلمة مشكولة', tool: { name: 'morph_analyze', description: 'تحليل صرفي لكلمة عربية بالمحلل الذري: الجذر والوزن والنوع والباب؛ يشترط كلمة مشكولة فشكّلها قبل الاستدعاء.', parameters: P({ word: { type: 'string', description: 'كلمة عربية واحدة مشكولة' } }, ['word']) }, step: 'يحلّل الكلمة صرفيًا',
      run: async function (a) {
        await script('/assets/nawa.morph.js'); var w = String(a.word || '').trim().split(/\s+/)[0]; if (!w || !root.NawaMorph) return 'لا كلمة.';
        if (!/[\u064B-\u0652]/.test(w)) return 'المحلل الصرفي يشترط كلمة مشكولة؛ أعد الاستدعاء بها مشكولة (مثل: مَكْتُوبٌ).';
        var an = root.NawaMorph.analyzeWord(w); if (!an || !an.length) return 'لا تحليل لهذه الكلمة (' + w + ').';
        return 'الكلمة بعد الضبط: ' + w + '\n' + an.slice(0, 5).map(function (x) { return '- ' + x.kind + ' | جذر: ' + x.root + ' | وزن: ' + x.pattern + ' | ' + x.type + (x.bab ? ' | باب: ' + x.bab : ''); }).join('\n');
      } },
    { id: 'dia', label: 'التشكيل', desc: 'مشكّل نواة العصبي', tool: { name: 'diacritize', description: 'تشكيل نص عربي بالمشكّل العصبي المدرَّب لدينا (الحد ٦٠٠ حرف). استعمله حين يطلب المستخدم تشكيل نص ولا تشكّل من عندك.', parameters: P({ text: { type: 'string', description: 'النص العربي المراد تشكيله' } }, ['text']) }, step: 'يشكّل النص',
      run: async function (a) { await script('/assets/nawa.dia.js'); var t = String(a.text || '').trim().slice(0, 600); if (!t || !root.NawaDia) return 'لا نص.'; return String(await root.NawaDia.run(t)); } },
    { id: 'wiki', label: 'ويكيبيديا', desc: 'للاستئناس وتحديد الاتجاه فقط', tool: { name: 'wikipedia', description: 'بحث في ويكيبيديا (العربية ثم الإنجليزية) للاستئناس وتحديد الاتجاه فقط، وليست مرجعًا موثّقًا؛ ما يخرج منه يُتحقَّق منه ببحث أعمق قبل الجزم.', parameters: P({ query: { type: 'string', description: 'عبارة البحث' } }, ['query']) }, step: 'يبحث في ويكيبيديا',
      run: function (a) { var q = String(a.query || '').trim(); return q ? wiki(q) : 'لا عبارة بحث.'; } }
  ];
  var ATT = [
    { name: 'attachments_list', description: 'يعرض أسماء الملفات التي أرفقها المستخدم في هذه المحادثة وأطوالها.' },
    { name: 'attachments_read', description: 'يقرأ نص ملف أرفقه المستخدم باسمه، ويمكن طلب جزء منه بالموضع. للتلخيص والتحليل والترجمة والتدقيق على الملف.', parameters: P({ name: { type: 'string', description: 'اسم الملف كما يعرضه attachments_list' }, from: { type: 'integer', description: 'موضع البداية بالحرف (اختياري)' } }, ['name']) }
  ];
  function attRun(name, a) {
    if (name === 'attachments_list') { var ks = Object.keys(attached); return ks.length ? ks.map(function (k) { return k + ' (' + attached[k].length + ' حرفًا)'; }).join('\n') : 'لا مرفقات.'; }
    var q = String(a.name || ''), k = attached[q] !== undefined ? q : Object.keys(attached).filter(function (x) { return x.indexOf(q) >= 0; })[0];
    if (k === undefined) return 'لا مرفق بهذا الاسم. استعمل attachments_list.';
    var f = Math.max(0, +a.from || 0), b = attached[k];
    return b.slice(f, f + 8000) + (b.length > f + 8000 ? '\n… (يتبع؛ الطول ' + b.length + ' حرفًا، استعمل from=' + (f + 8000) + ')' : '');
  }

  var on = {}; C.forEach(function (c) { on[c.id] = true; });
  try { var sv = JSON.parse(localStorage.getItem(LS) || 'null'); if (sv) Object.keys(sv).forEach(function (k) { if (k in on) on[k] = !!sv[k]; }); } catch (e) { /* */ }
  function persist() { try { localStorage.setItem(LS, JSON.stringify(on)); } catch (e) { /* */ } }
  var byTool = {}; C.forEach(function (c) { byTool[c.tool.name] = c; });

  root.NawaTools = {
    connectors: function () { return C.map(function (c) { return { id: c.id, label: c.label, desc: c.desc, on: !!on[c.id] }; }); },
    set: function (id, v) { if (id in on) { on[id] = !!v; persist(); } },
    // الأدوات المتاحة الآن: موصّلات مفعّلة، ومعها أدوات المرفقات إن وُجدت مرفقات
    defs: function () { var t = C.filter(function (c) { return on[c.id]; }).map(function (c) { return c.tool; }); if (Object.keys(attached).length) t = t.concat(ATT); return t; },
    label: function (name) { var c = byTool[name]; return c ? { label: c.label, step: c.step } : /^attachments_/.test(name) ? { label: 'المرفقات', step: 'يقرأ المرفق' } : { label: name, step: 'يستعمل أداة' }; },
    exec: async function (name, args) {
      args = args || {};
      if (/^attachments_/.test(name)) return attRun(name, args);
      var c = byTool[name]; if (!c) return 'أداة غير معروفة.';
      try { return String(await c.run(args)); } catch (e) { return 'تعذّر تنفيذ الأداة: ' + (e && e.message || e); }
    },
    verify: function (t, r) { return verify(t, r).catch(function () { return { text: t, bad: false }; }); },
    attach: function (name, text) { attached[name] = String(text); },
    detach: function (name) { delete attached[name]; },
    attached: function () { return Object.keys(attached).map(function (k) { return { name: k, len: attached[k].length }; }); },
    clearAttached: function () { attached = {}; }
  };
})(window);
