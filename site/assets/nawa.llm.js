// خانة التوليد في نواة: نموذج مفتوح الأوزان مؤقتًا إلى حين اكتمال نموذج نواة الخاص.
// يعمل في متصفح المستخدم على WebGPU، يُنزَّل مرة ويُحفظ؛ لا مفاتيح ولا خوادم خارجية.
(function (root) {
  var LS = 'nawa.llm', WEBLLM = 'https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.79/+esm';
  var LOCAL = { light: { id: 'Qwen3-1.7B-q4f16_1-MLC', label: 'Qwen3 1.7B', size: '١ جيجابايت' } };
  var cfg = null, engine = null, loading = null, state = { phase: 'off', text: '' };
  function save() { try { localStorage.setItem(LS, JSON.stringify(cfg)); } catch (e) {} }
  function load() { try { cfg = JSON.parse(localStorage.getItem(LS) || 'null'); } catch (e) { cfg = null; } }
  load();
  function hasGPU() { return !!(root.navigator && root.navigator.gpu); }
  // الأصل: وسيط الخادم (/api/chat) يخدم الحوار العام فورًا بلا تنزيل؛ النموذج المحلي خيار يختاره المستخدم صراحةً
  var cloud = 'ok';
  function enabled() { return !!(cfg && cfg.mode === 'local') || cloud !== 'dead'; }
  function isLocal() { return !!(cfg && cfg.mode === 'local'); }
  function modelName() { return isLocal() ? LOCAL.light.label : 'Gemini'; }
  // يعيد {text, calls}: النص المبثوث، وطلبات الأدوات إن أرسلها الوسيط بعد الفاصل \u0001 في آخر البث
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  async function chatCloud(messages, onTok, tools) {
    var body = { messages: messages.map(function (x) { var o = { role: x.role, content: x.content }; if (x.calls) o.calls = x.calls; if (x.name) o.name = x.name; return o; }) };
    if (tools && tools.length) body.tools = tools;
    try { var tr = window.NawaTier && window.NawaTier(); if (tr) body.tier = tr; } catch (x) { /* */ }
    // أعطال الخدمة المجانية عابرة وتأتي دفعات (ازدحام، حصة لحظية): تُعاد المحاولة مرتين بفاصل قبل أن يُعدّ الطلب فاشلًا؛ والرفض النهائي (لا مفتاح، طلب مرفوض، حدّ الاستخدام) لا يُعاد
    var r = null, err = 'net', waits = [0, 1500, 4000];
    for (var a = 0; a < waits.length; a++) {
      if (waits[a]) await wait(waits[a]);
      try { r = await fetch('/api/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }); } catch (x) { r = null; err = 'net'; continue; }
      if (r.ok) break;
      var e = ''; try { e = (await r.json()).error; } catch (x) { e = ''; }
      if (r.status === 404) e = 'nokey';
      if (e === 'nokey') cloud = 'dead';
      err = e || String(r.status);
      if (!/^(upstream|quota|net|5\d\d)$/.test(err)) break;
      r = null;
    }
    if (!r || !r.ok) throw new Error('cloud:' + err);
    var rd = r.body.getReader(), dec = new TextDecoder(), acc = '';
    for (;;) { var c = await rd.read(); if (c.done) break; acc += dec.decode(c.value, { stream: true }); onTok(acc.split('\u0001')[0]); }
    var parts = acc.split('\u0001'), calls = [];
    if (parts.length > 1) { try { calls = JSON.parse(parts[1]) || []; } catch (x) { calls = []; } }
    var text = parts[0].trim();
    if (!text && !calls.length) throw new Error('cloud:empty');
    return { text: text, calls: calls };
  }
  // حلقة الأدوات: النموذج يطلب أداة، ينفّذها المتصفح (exec)، وتعود النتيجة إليه ليكمل؛ أربع جولات كحد أقصى، والأخيرة بلا أدوات فيُجيب نصًّا
  async function chatTools(messages, tools, exec, onTok, onStep) {
    var ms = messages.slice(), STEPS = 4;
    for (var step = 0; step < STEPS; step++) {
      var o;
      // رفض الأدوات من الخدمة (400 أو عطل) لا يعطّل الحوار: تُعاد المحاولة مرة بلا أدوات
      try { o = await chatCloud(ms, onTok, step < STEPS - 1 ? tools : null); } catch (e) { if (step === 0 && /^cloud:(bad|400)$/.test(String(e && e.message))) o = await chatCloud(ms, onTok, null); else throw e; }
      if (!o.calls.length) return o.text;
      ms.push({ role: 'assistant', content: o.text || '', calls: o.calls });
      for (var i = 0; i < o.calls.length; i++) {
        var c = o.calls[i], res;
        try { res = await exec(c.name, c.args || {}); } catch (e) { res = 'تعذّر تنفيذ الأداة: ' + (e && e.message || e); }
        res = String(res == null ? '' : res).slice(0, 7000);
        if (onStep) onStep(c, res);
        ms.push({ role: 'tool', name: c.name, content: res });
      }
    }
    throw new Error('cloud:empty');
  }
  // يحذف وسم التفكير: كتلًا مكتملة، وما بعد وسم لم يُغلق بعد
  function clean(t) { t = String(t).replace(/<think>[\s\S]*?<\/think>/g, ''); var i = t.indexOf('<think>'); if (i >= 0) t = t.slice(0, i); return t.replace(/^\s+/, ''); }
  async function ensureLocal(onP) {
    if (engine) return engine;
    if (!hasGPU()) throw new Error('nogpu');
    if (loading) return loading;
    state = { phase: 'loading', text: 'يُهيَّأ النموذج…' };
    loading = (async function () {
      var m = await import(WEBLLM);
      var ids = [LOCAL.light.id, 'Qwen3-1.7B-q4f32_1-MLC'], err = null;
      for (var k = 0; k < ids.length && !engine; k++) {
        try { engine = await m.CreateMLCEngine(ids[k], { initProgressCallback: function (p) { state = { phase: 'loading', text: p.text || '', progress: p.progress }; if (onP) onP(state); } }); } catch (e) { err = e; engine = null; }
      }
      if (!engine) throw err || new Error('load');
      state = { phase: 'ready', text: '' }; return engine;
    })();
    try { return await loading; } finally { loading = null; }
  }
  // يعيد وعدًا بالنص الكامل؛ onTok تُستدعى بالنص المتراكم
  async function chat(messages, onTok, onP) {
    if (!enabled()) throw new Error('disabled');
    var acc = '';
    if (!isLocal()) return (await chatCloud(messages, onTok, null)).text;
    if (cfg.mode === 'local') {
      var en = await ensureLocal(onP), ms = messages.map(function (x) { return { role: x.role, content: x.content }; });
      var last = ms[ms.length - 1]; if (last && last.role === 'user') last.content += ' /no_think';
      var st = await en.chat.completions.create({ messages: ms, stream: true, temperature: 0.6, max_tokens: 900 });
      for await (var c of st) { var d = c.choices[0] && c.choices[0].delta && c.choices[0].delta.content; if (d) { acc += d; onTok(clean(acc)); } }
      return clean(acc);
    }
    return clean(acc);
  }
  function system(sources, name) {
    var s = 'أنت «نواة»، ذكاء اصطناعي عربي. أجب بالعربية الفصيحة الميسّرة ما لم يكتب المستخدم بلغة أخرى، بوضوح ومباشرة ودون حشو، وبقدر ما يحتاجه السؤال. لا تختلق معلومة ولا مصدرًا ولا اقتباسًا؛ إن لم تكن متأكدًا فقل ذلك. ' +
      'من قدرات نواة المضافة: تشكيل النصوص، والتصريف، والبحث في نصوص الفقه الشافعي، والبحث الموثَّق في الويب وفي ملفات المستخدم، وكتابة البرامج وتشغيلها. ' +
      'معلومات عن نفسك، التزم بها ولا تضف إليها: أنت «نواة»، مشروع عربي مستقل من مشروع «ضاد» (لغة برمجة عربية)، وصانعك مطوّر مشروع ضاد ونواة، لا OpenAI ولا Google ولا أي شركة أخرى. ' +
      'تعمل داخل صفحة ويب: الواجهة وأدواتك المتخصصة (التشكيل والصرف والفقه الشافعي والمصحف والمكتبة) تعمل في متصفح المستخدم، ' +
      (/gemma|qwen|llama/i.test(name)
        ? 'والحوار العام يعمل الآن بنموذج مفتوح الأوزان (' + name + ') على جهاز المستخدم نفسه. '
        : 'والحوار العام يمرّ عبر خادم الموقع إلى نموذج لغوي خارجي مجاني مؤقت يُختار تلقائيًا بين مزوّدين، فإن سُئلت عن النموذج فقل إنك تعمل مؤقتًا فوق نموذج خارجي دون جزم بأيّهما. ') +
      'ونموذج نواة الخاص المدرَّب من الصفر قيد البناء ولم يبدأ العمل بعد. لا تذكر أجهزة ولا أنظمة تشغيل ولا أحجام معلمات ولا بيانات تدريب لا تعرفها، وقل «لا أعرف» عمّا لم يُذكر هنا. صِغ هذه المعلومات بأسلوبك في كل مرة لا بعبارة محفوظة.';
    s += ' لا تتحدث عن نفسك ولا عن النموذج الذي تعمل فوقه إلا إذا سُئلت عن ذلك صراحة؛ وفي بقية الأسئلة أجب عن السؤال وحده. لا تضع أرقامًا بين معقوفين مثل [1] إلا إذا وُجدت مصادر مرقّمة أدناه. الأسئلة العامة المعروفة أجب عنها من معرفتك مباشرة. وفي الفقه والحديث والتفسير والجرح والتعديل: لا تنقل نصًّا ولا حكمًا ولا قول عالم ولا إسنادًا إلا إن كنت متأكدًا منه أو ورد في المصادر أدناه؛ وما لا تتأكد منه فقل إنك لا تتأكد منه، ولا تُكمله بما يشبهه.';
    s += ' وإذا طُلب تخريج حديث أو الحكم عليه: ابدأ بنص الحديث كما ورد في المصادر المجلوبة أو في نتائج أدوات البحث لا من ذاكرتك، ثم اذكر مخرّجيه وأقوال أهل العلم فيه بحسب المصادر وحدها مع اسم المصدر لكل نقل، ولا تذكر رقم حديث ولا جزءًا ولا صفحة لم يرد في المصادر. فإن لم تجد الحديث في المصادر فقل ذلك صراحة، وما تعرفه عنه قله بعبارة غير جازمة مع التنبيه إلى وجوب الرجوع إلى كتب التخريج.';
    if (sources && sources.length) s += '\n\nمصادر جُلبت لهذا السؤال بالبحث الآلي وقد لا تتعلق به؛ إن لم تتعلق بسؤال المستخدم فتجاهلها كلها ولا تذكرها، وإن تعلقت فاذكر اسم المصدر الذي أخذت منه ولا تنسب إليها ما ليس فيها:\n' + sources.map(function (x, i) { return '[' + (i + 1) + '] ' + x.name + '\n' + x.text; }).join('\n\n');
    return s;
  }
  root.NawaLLM = {
    enabled: enabled, hasGPU: hasGPU, modelName: modelName, chat: chat, chatTools: chatTools, isLocal: isLocal, system: system, clean: clean, state: function () { return state; }, local: LOCAL,
    useLocal: function () { cfg = { mode: 'local' }; save(); },
    off: function () { cfg = null; engine = null; save(); }, cloudDead: function () { return cloud === 'dead'; }, retryCloud: function () { cloud = 'ok'; }
  };
})(window);
