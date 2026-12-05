/* مجسّم المصنع الحي لنواة: يحسب حالة كل عقدة ومحطة من بيانات حقيقية (الطابور، السلّم، تشغيلات Actions، مقاييس البيانات)
   ويرسمها خريطة تتجدد وحدها. اللون: أخضر = منجز، برتقالي = جارٍ، أحمر ثابت = ينتظر في الطابور، أحمر يومض = متأخر أو متعثّر، رمادي = لا بيانات.
   الحساب (compute) دالة صرفة تُختبر في Node؛ الرسم (draw) فوق DOM. */
(function (root) {
  'use strict';
  var HOUR = 3600000;

  // ---------- طوبولوجيا المصنع (ثابتة: ما هي العقد وكيف تتصل) ----------
  var NODES = [
    { id: 'src',     x: 900, y: 90,  t: 'مصادر البيانات',  role: 'ويكيبيديا · C4 · FineWeb2 · OpenITI · ويكي مصدر', kind: 'source' },
    { id: 'ingest',  x: 750, y: 90,  t: 'الاستيعاب',        role: 'يجلب الشظايا ويرشّحها ويرفعها',               kind: 'job', wf: ['ingest-par', 'ingest'], late: 24 * HOUR },
    { id: 'store',   x: 600, y: 90,  t: 'مخزن البيانات',    role: 'Hugging Face · nawa-data (خام ومجهَّز)',      kind: 'store' },
    { id: 'prepare', x: 450, y: 90,  t: 'التجهيز',          role: 'محلل صرفي ومجزِّئ وفحوص الجودة',               kind: 'job', wf: ['prepare'], late: 24 * HOUR },
    { id: 'worker',  x: 300, y: 90,  t: 'عامل محلي',        role: 'حاسوب المالك (مخطَّط): تجهيز وتدريب صغير',     kind: 'planned' },
    { id: 'queue',   x: 750, y: 235, t: 'الطابور',          role: 'queue.json: ما ينتظر ويجري والتهدئة',          kind: 'queue' },
    { id: 'steward', x: 600, y: 235, t: 'المناوب (الموزِّع)', role: 'يحكم على آخر عمل ويرسل التالي كل ٣ دقائق',    kind: 'service', wf: ['steward'], late: 20 * 60000 },
    { id: 'train',   x: 900, y: 380, t: 'التدريب',          role: 'train.yml يطلق كيرنل Kaggle',                 kind: 'job', wf: ['train'], late: 6 * HOUR, station: 'train' },
    { id: 'kaggle',  x: 750, y: 380, t: 'Kaggle GPU',       role: 'البطاقة: حصة أسبوعية مجانية',                 kind: 'gpu' },
    { id: 'eval',    x: 600, y: 380, t: 'التقييم',          role: 'قياس مجمَّد e5_nb1 على الأوزان',              kind: 'job', wf: ['train'], late: 2 * HOUR, station: 'eval' },
    { id: 'gate',    x: 450, y: 380, t: 'البوابة',          role: 'تقارن المقاييس بالعتبات وتقرر الترقي',        kind: 'gate' },
    { id: 'weights', x: 300, y: 380, t: 'الأوزان',          role: 'Hugging Face · nawa-L<n> لكل مستوى',          kind: 'weights' },
    { id: 'site',    x: 150,  y: 380, t: 'الموقع',           role: 'Vercel · نواة في المتصفح',                    kind: 'site' }
  ];
  var EDGES = [
    ['src', 'ingest'], ['ingest', 'store'], ['store', 'prepare'], ['prepare', 'store'],
    ['steward', 'ingest'], ['steward', 'prepare'], ['steward', 'train'], ['queue', 'steward'],
    ['train', 'kaggle'], ['kaggle', 'eval'], ['eval', 'gate'], ['gate', 'weights'], ['weights', 'site'],
    ['steward', 'gate']
  ];
  var STATIONS = [['data', 'بيانات'], ['prep', 'تجهيز'], ['train', 'تدريب'], ['eval', 'تقييم'], ['gate', 'بوابة']];

  // ---------- الحساب ----------
  function ts(s) { return s ? new Date(s).getTime() : null; }
  function active(r) { return r.status === 'in_progress'; }
  function waiting(r) { return r.status === 'queued' || r.status === 'pending' || r.status === 'waiting' || r.status === 'requested'; }
  function inWf(r, wf) { return wf.indexOf(r.name) >= 0; }

  function jobState(node, runs, q, now) {
    var mine = (runs || []).filter(function (r) { return inWf(r, node.wf); });
    var run = q && q.running, st = run && run.ladder && run.ladder.station;
    var mineForStation = mine;
    var out = { state: 'unknown', sub: '', since: null, runs: mine.slice(0, 5) };
    if (node.station) {   // التدريب والتقييم يتشاركان train.yml: يُفرَّقان بمحطة العنصر الجاري
      var act = mine.filter(active), wait = mine.filter(waiting);
      var isMe = run ? (st === node.station || (!st && node.station === 'train')) : true;
      if (act.length && isMe) { out.state = 'running'; out.since = ts(act[0].run_started_at || act[0].created_at); out.sub = run ? run.id : ''; return fin(node, out, now); }
      if (wait.length && isMe) { out.state = 'queued'; out.sub = 'ينتظر مشغِّلًا'; return out; }
      mineForStation = mine.filter(function (r) { return r.status === 'completed'; });
      if (!mineForStation.length) { out.state = mine.length || run ? 'queued' : 'unknown'; return out; }
      var lastc = mineForStation[0];
      if (!isMe && run) { out.state = 'queued'; out.sub = 'بعد ' + (st === 'train' ? 'التدريب' : 'المحطة الحالية'); return out; }
      out.since = ts(lastc.updated_at);
      if (lastc.conclusion === 'success') { out.state = 'done'; out.sub = 'آخر نجاح'; } else if (lastc.conclusion === 'cancelled') { out.state = 'done'; out.sub = 'أُلغي ثم أُتمّ على Kaggle'; } else { out.state = 'late'; out.sub = 'فشل آخر تشغيل'; }
      return out;
    }
    var a = mine.filter(active), w = mine.filter(waiting), c = mine.filter(function (r) { return r.status === 'completed'; });
    if (a.length) { out.state = 'running'; out.since = ts(a[0].run_started_at || a[0].created_at); out.sub = a.length > 1 ? a.length + ' مهام' : ''; return fin(node, out, now); }
    if (w.length) { out.state = 'queued'; out.sub = 'ينتظر مشغِّلًا'; return out; }
    if (!c.length) { out.state = 'unknown'; return out; }
    out.since = ts(c[0].updated_at);
    if (c[0].conclusion === 'success') { out.state = 'done'; out.sub = 'آخر نجاح'; if (node.late && now - out.since > node.late) { out.state = 'late'; out.sub = 'مضى وقت طويل على آخر نجاح'; } }
    else if (c[0].conclusion === 'cancelled') { out.state = 'done'; out.sub = 'أُلغي'; }
    else { out.state = 'late'; out.sub = 'فشل آخر تشغيل'; }
    return out;
  }
  function fin(node, out, now) {   // جارٍ لكنه تجاوز المتوقع: متأخر
    if (out.since && node.late && now - out.since > node.late) { out.state = 'late'; out.sub = 'يجري أطول من المتوقع'; }
    return out;
  }

  function compute(inp) {
    var now = inp.now || Date.now(), q = inp.queue || null, L = (inp.ladder && inp.ladder.levels) ? inp.ladder : null;
    var runs = inp.runs || null, m = inp.metrics || null, lad = q && q.ladder;
    var hold = q && q.hold_until && ts(q.hold_until) > now;
    var res = { nodes: {}, edges: [], stations: [], levels: [], now: now };

    NODES.forEach(function (n) {
      var o = { id: n.id, t: n.t, role: n.role, x: n.x, y: n.y, state: 'unknown', sub: '', since: null, runs: [], extra: [] };
      if (n.kind === 'job' || n.kind === 'service') {
        if (!runs) { o.state = 'unknown'; o.sub = 'تعذّرت قراءة التشغيلات'; }
        else if (n.kind === 'service') {
          var mine = runs.filter(function (r) { return inWf(r, n.wf); }), act = mine.filter(active);
          o.runs = mine.slice(0, 5);
          if (act.length) { o.state = 'done'; o.sub = 'يسهر الآن'; o.alive = true; o.since = ts(act[0].run_started_at || act[0].created_at); }
          else if (mine.length) { o.since = ts(mine[0].updated_at); o.state = (now - o.since > n.late) ? 'late' : 'queued'; o.sub = o.state === 'late' ? 'لا نسخة تعمل' : 'تُعيد إطلاق نفسها'; }
        } else { var js = jobState(n, runs, q, now); for (var k in js) o[k] = js[k]; }
      } else if (n.kind === 'queue') {
        if (!q) { o.sub = 'لا بيانات'; }
        else {
          var nj = (q.jobs || []).length, run = q.running;
          o.extra.push(['في الانتظار', nj], ['الجاري', run ? run.id : '—']);
          if (hold) { o.state = 'late'; o.sub = 'تهدئة حتى ' + new Date(q.hold_until).toLocaleTimeString('ar-EG'); o.since = ts(q.hold_until); }
          else if (run) { o.state = 'running'; o.sub = run.id; o.since = ts(run.dispatched); }
          else if (nj) { o.state = 'queued'; o.sub = nj + ' في الانتظار'; }
          else { o.state = 'done'; o.sub = q.perpetual ? 'التالي: ' + q.perpetual.id : 'فارغ'; }
          if (q.fails) o.extra.push(['إخفاقات متتالية', q.fails]);
        }
      } else if (n.kind === 'source') {
        var ns = m && m.totals ? m.totals.sources : 0;
        if (m) { o.state = ns ? 'done' : 'queued'; o.sub = ns + ' مصدر'; o.since = ts(m.updated); }
      } else if (n.kind === 'store') {
        if (m && m.totals) {
          var chars = Math.round((m.totals.chars || 0) / 1e6);
          o.extra.push(['الحجم', chars.toLocaleString('ar-EG') + ' مليون حرف'], ['وثائق', (m.totals.docs || 0).toLocaleString('ar-EG')]);
          o.since = ts(m.updated); o.state = (o.since && now - o.since > 12 * HOUR) ? 'late' : 'done'; o.sub = chars.toLocaleString('ar-EG') + ' م حرف';
        }
      } else if (n.kind === 'gpu') {
        var tr = res.nodes.train; // التدريب يُحسب قبل Kaggle بحسب الترتيب أدناه
        o.state = 'unknown';
      } else if (n.kind === 'gate' || n.kind === 'weights') {
        if (lad) {
          var okl = (lad.history || []).filter(function (x) { return x.ok; });
          if (n.kind === 'weights') { o.state = okl.length ? 'done' : 'queued'; o.sub = okl.length ? okl.length + ' مستوى محفوظ' : 'لا مستوى اجتاز بعد'; o.extra.push(['المستوى الحالي', lad.level]); }
          else { var lastg = (lad.history || []).slice(-1)[0]; o.state = lad.station === 'gate' ? 'running' : (lastg ? (lastg.ok ? 'done' : 'late') : 'queued'); o.sub = lastg ? (lastg.ok ? 'اجتاز المستوى ' + lastg.level : 'لم يجتز ' + lastg.level) : 'لم تُحكم بعد'; if (lastg) o.since = ts(lastg.t); }
          if (lad.stuck && n.kind === 'gate') { o.state = 'late'; o.sub = 'تعثّر المستوى ' + lad.stuck.level; }
        }
      } else if (n.kind === 'site') {
        if (inp.site === true) { o.state = 'done'; o.sub = 'يستجيب'; } else if (inp.site === false) { o.state = 'late'; o.sub = 'لا يستجيب'; }
      } else if (n.kind === 'planned') { o.state = 'planned'; o.sub = 'غير موصول'; }
      res.nodes[n.id] = o;
    });
    // Kaggle يتبع التدريب أو التقييم الجاريين
    var kg = res.nodes.kaggle, tr2 = res.nodes.train, ev = res.nodes.eval;
    if (tr2.state === 'running' || ev.state === 'running') { kg.state = 'running'; kg.sub = 'يعمل الآن'; kg.since = (tr2.state === 'running' ? tr2 : ev).since; }
    else if (hold) { kg.state = 'late'; kg.sub = 'حصة أو تعثّر: تهدئة'; }
    else if (tr2.state === 'queued' || ev.state === 'queued') { kg.state = 'queued'; kg.sub = 'ينتظر'; }
    else if (tr2.state === 'done' || ev.state === 'done') { kg.state = 'done'; kg.sub = 'متاح'; }
    if (res.nodes.worker) res.nodes.worker.runs = [];

    EDGES.forEach(function (e) {
      var a = res.nodes[e[0]], b = res.nodes[e[1]];
      var flow = (a.state === 'running' || b.state === 'running') && a.state !== 'unknown' && b.state !== 'planned';
      res.edges.push({ from: e[0], to: e[1], state: b.state === 'late' ? 'late' : (flow ? 'running' : (a.state === 'done' && b.state === 'done' ? 'done' : 'idle')), flow: flow });
    });

    // محطات المستوى الحالي: ما سبق منجز، الحالي جارٍ أو ينتظر، وما بعده في الانتظار
    if (lad && L) {
      var order = ['data', 'prep', 'train', 'eval', 'gate'], cur = order.indexOf(lad.station);
      var curState = (res.nodes.queue.state === 'late') ? 'late' : (lad.station === 'data' ? res.nodes.ingest.state : lad.station === 'prep' ? res.nodes.prepare.state : lad.station === 'train' ? res.nodes.train.state : lad.station === 'eval' ? res.nodes.eval.state : res.nodes.gate.state);
      STATIONS.forEach(function (s, i) { res.stations.push({ id: s[0], t: s[1], state: i < cur ? 'done' : (i === cur ? (curState === 'unknown' || curState === 'done' ? 'running' : curState) : 'queued') }); });
      var hs = {}; (lad.history || []).forEach(function (x) { if (x.ok) hs[x.level] = 1; });
      L.levels.forEach(function (l) {
        var blocked = (l.needs || []).filter(function (f) { return (lad.features || []).indexOf(f) < 0; });
        var st = hs[l.id] ? 'done' : (l.id === lad.level ? (hold ? 'late' : 'running') : 'queued');
        res.levels.push({ id: l.id, t: l.name, state: st, blocked: blocked.length && !hs[l.id] && l.id !== lad.level ? blocked : null });
      });
      res.level = lad.level;
    }
    var states = Object.keys(res.nodes).map(function (k) { return res.nodes[k].state; });
    res.overall = states.indexOf('late') >= 0 ? 'late' : (states.indexOf('running') >= 0 ? 'running' : 'done');
    res.counts = {}; states.forEach(function (s) { res.counts[s] = (res.counts[s] || 0) + 1; });
    return res;
  }

  // ---------- الرسم ----------
  var LABEL = { done: 'منجز', running: 'جارٍ', queued: 'ينتظر', late: 'متأخر', unknown: 'لا بيانات', planned: 'مخطَّط' };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function age(t, now) {
    if (!t) return '';
    var s = Math.max(0, Math.round((now - t) / 1000));
    if (s < 90) return 'منذ لحظات';
    if (s < 5400) return 'منذ ' + Math.round(s / 60).toLocaleString('ar-EG') + ' د';
    if (s < 172800) return 'منذ ' + Math.floor(s / 3600).toLocaleString('ar-EG') + ' س ' + Math.round((s % 3600) / 60).toLocaleString('ar-EG') + ' د';
    return 'منذ ' + Math.round(s / 86400).toLocaleString('ar-EG') + ' يوم';
  }
  function until(t, now) { var s = Math.round((t - now) / 60000); return s <= 0 ? '' : 'بعد ' + (s >= 60 ? Math.floor(s / 60).toLocaleString('ar-EG') + ' س ' + (s % 60).toLocaleString('ar-EG') + ' د' : s.toLocaleString('ar-EG') + ' د'); }

  function svg(res) {
    var W = 1000, H = 470, bw = 130, bh = 66, s = [];
    s.push('<svg class="fx" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="مجسّم مصنع نواة الحي">');
    s.push('<defs><marker id="fxa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor"/></marker></defs>');
    res.edges.forEach(function (e) {
      var a = res.nodes[e.from], b = res.nodes[e.to];
      var ax = a.x, ay = a.y, bx = b.x, by = b.y, d;
      if (ay === by) { var dir = bx < ax ? -1 : 1, off = (e.from === 'prepare' && e.to === 'store') ? 12 : 0; d = 'M' + (ax + dir * bw / 2) + ' ' + (ay + off) + ' L' + (bx - dir * bw / 2) + ' ' + (by + off); }
      else { var vy = by > ay ? 1 : -1; d = 'M' + ax + ' ' + (ay + vy * bh / 2) + ' C' + ax + ' ' + ((ay + by) / 2) + ' ' + bx + ' ' + ((ay + by) / 2) + ' ' + bx + ' ' + (by - vy * bh / 2); }
      s.push('<path class="e ' + e.state + (e.flow ? ' flow' : '') + '" d="' + d + '" marker-end="url(#fxa)"/>');
    });
    Object.keys(res.nodes).forEach(function (k) {
      var n = res.nodes[k], x = n.x - bw / 2, y = n.y - bh / 2;
      s.push('<g class="nd ' + n.state + '" data-id="' + n.id + '" tabindex="0" role="button" aria-label="' + esc(n.t + ': ' + LABEL[n.state]) + '">');
      s.push('<rect x="' + x + '" y="' + y + '" width="' + bw + '" height="' + bh + '" rx="12"/>');
      s.push('<text class="tt" x="' + n.x + '" y="' + (n.y - 8) + '" text-anchor="middle">' + esc(n.t) + '</text>');
      s.push('<text class="sb" x="' + n.x + '" y="' + (n.y + 9) + '" text-anchor="middle">' + esc(n.sub || LABEL[n.state]) + '</text>');
      s.push('<text class="ag" x="' + n.x + '" y="' + (n.y + 25) + '" text-anchor="middle">' + esc(age(n.since, res.now)) + '</text>');
      s.push('</g>');
    });
    s.push('</svg>');
    return s.join('');
  }
  function strip(items, title, res) {
    return '<div class="fxs"><b>' + esc(title) + '</b>' + items.map(function (x) { return '<span class="' + x.state + (x.blocked ? ' blk' : '') + '" title="' + esc(x.t + (x.blocked ? ' — ينتظر: ' + x.blocked.join('، ') : '')) + '">' + esc(x.short || x.t) + '' + '</span>'; }).join('') + '</div>';
  }
  function detail(res, id) {
    var n = res.nodes[id]; if (!n) return '';
    var h = '<div class="fxd ' + n.state + '"><h4>' + esc(n.t) + ' <em>' + LABEL[n.state] + '</em></h4><p>' + esc(n.role) + '</p>';
    if (n.sub) h += '<p>' + esc(n.sub) + (n.since ? ' · ' + age(n.since, res.now) : '') + '</p>';
    if (n.extra && n.extra.length) h += '<table>' + n.extra.map(function (r) { return '<tr><td>' + esc(r[0]) + '</td><td>' + esc(r[1]) + '</td></tr>'; }).join('') + '</table>';
    if (n.runs && n.runs.length) h += '<table>' + n.runs.map(function (r) { var c = r.status !== 'completed' ? 'جارٍ' : (r.conclusion === 'success' ? 'نجح' : (r.conclusion === 'cancelled' ? 'أُلغي' : 'فشل')); return '<tr><td><a href="' + esc(r.html_url || '#') + '" target="_blank" rel="noopener">' + esc(r.name) + '</a></td><td class="' + (c === 'نجح' ? 'done' : c === 'جارٍ' ? 'running' : 'late') + '">' + c + '</td><td>' + esc(age(ts(r.updated_at), res.now)) + '</td></tr>'; }).join('') + '</table>';
    return h + '</div>';
  }
  function legend() {
    return '<div class="fxl"><span class="done">منجز</span><span class="running">جارٍ</span><span class="queued">ينتظر في الطابور</span><span class="late">متأخر / متعثّر</span><span class="unknown">لا بيانات</span></div>';
  }
  function draw(host, res, sel) {
    var stations = res.stations.length ? strip(res.stations, 'المستوى ' + res.level.toLocaleString('ar-EG') + ' · المحطات', res) : '';
    var levels = res.levels.length ? strip(res.levels.map(function (l) { return { state: l.state, t: l.t, short: l.id.toLocaleString('ar-EG'), blocked: l.blocked }; }), 'المستويات', res) : '';
    var clock = '<div class="fxh"><b class="fxo ' + res.overall + '">' + (res.overall === 'late' ? 'يحتاج انتباهًا' : res.overall === 'running' ? 'المصنع يعمل' : 'مستقر') + '</b><span class="fxc">' + new Date(res.now).toLocaleTimeString('ar-EG') + '</span>' + legend() + '</div>';
    host.innerHTML = clock + svg(res) + stations + levels + '<div class="fxdet">' + (sel ? detail(res, sel) : '<p class="fxhint">اضغط أي عقدة لتفاصيلها وآخر تشغيلاتها.</p>') + '</div>';
    return host;
  }

  function mount(host, getInputs, opts) {
    opts = opts || {};
    var sel = null, last = null;
    function paint() { last = compute(getInputs()); draw(host, last, sel); }
    host.addEventListener('click', function (e) {
      var g = e.target.closest && e.target.closest('.nd'); if (!g) return;
      sel = g.getAttribute('data-id'); paint();
    });
    host.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { var g = e.target.closest && e.target.closest('.nd'); if (g) { sel = g.getAttribute('data-id'); paint(); } } });
    paint();
    var timer = setInterval(paint, opts.every || 1000);   // الساعة والأعمار تتحرك كل ثانية؛ والبيانات تُجلب بوتيرتها
    return { repaint: paint, stop: function () { clearInterval(timer); }, last: function () { return last; } };
  }

  var api = { compute: compute, draw: draw, mount: mount, NODES: NODES, EDGES: EDGES };

  // ---------- الإقلاع في الصفحة: جلب البيانات الحقيقية وتجديدها ----------
  if (typeof document !== 'undefined') {
    var start = function () {
      var host = document.getElementById('factory'); if (!host) return;
      var R = 'https://raw.githubusercontent.com/kaledgmal71-commits/dhad/', A = 'https://api.github.com/repos/kaledgmal71-commits/dhad/';
      var D = { queue: null, ladder: null, metrics: null, runs: null, site: null };
      function get(u) { return fetch(u, { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
      function pull(k, u, f) { return get(u).then(function (x) { D[k] = f ? f(x) : x; }).catch(function () {}); }
      function slow() {
        pull('queue', R + 'main/tools/ops/queue.json'); pull('ladder', R + 'main/tools/ops/ladder.json');
        pull('metrics', R + 'builder-results/lm/data-metrics.json');
        fetch('/api/keepalive', { cache: 'no-store' }).then(function (r) { D.site = r.ok; }).catch(function () { D.site = false; });
      }
      function runs() { pull('runs', A + 'actions/runs?per_page=40', function (x) { return x.workflow_runs; }); }
      slow(); runs(); setInterval(slow, 60000); setInterval(runs, 240000);
      mount(host, function () { return { queue: D.queue, ladder: D.ladder, metrics: D.metrics, runs: D.runs, site: D.site, now: Date.now() }; });
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.NawaFactory = api;
})(typeof window !== 'undefined' ? window : globalThis);
