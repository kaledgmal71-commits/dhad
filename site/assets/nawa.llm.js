// خانة التوليد في نواة: نموذج مفتوح الأوزان للحوار العام إلى جانب نموذج نواة الخاص المتخصص.
// يعمل في متصفح المستخدم، يُنزَّل مرة ويُحفظ؛ لا مفاتيح ولا خوادم خارجية.
// المسار الأول: WebGPU (Qwen3 1.7B). الاحتياطي لما لا يدعم WebGPU: المعالج عبر WASM (Qwen3 0.6B).
// يُفعَّل تلقائيًّا؛ لا يُعطَّل إلا إن عطّله المستخدم بنفسه أو كان توفير البيانات مفعّلًا.
(function (root) {
  var LS = 'nawa.llm', WEBLLM = 'https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.79/+esm', TJS = 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2/+esm';
  var LOCAL = { light: { id: 'Qwen3-1.7B-q4f16_1-MLC', label: 'Qwen3 1.7B', size: '١ جيجابايت' }, cpu: { id: 'onnx-community/Qwen3-0.6B-ONNX', label: 'Qwen3 0.6B', size: '٦٠٠ ميجابايت' } };
  var cfg = null, engine = null, loading = null, backend = '', state = { phase: 'off', text: '' };
  function save() { try { localStorage.setItem(LS, JSON.stringify(cfg)); } catch (e) {} }
  function load() { try { cfg = JSON.parse(localStorage.getItem(LS) || 'null'); } catch (e) { cfg = null; } }
  load();
  function hasGPU() { return !!(root.navigator && root.navigator.gpu); }
  function hasWasm() { return typeof root.WebAssembly === 'object'; }
  // توفير البيانات أو الشبكة الخلوية: لا تنزيل تلقائي لمئات الميجابايت دون موافقة
  function metered() { var c = root.navigator && (root.navigator.connection || root.navigator.mozConnection); return !!(c && (c.saveData || c.type === 'cellular')); }
  function userOff() { return !!(cfg && cfg.mode === 'off'); }
  function enabled() { if (userOff()) return false; if (cfg && cfg.mode === 'local') return true; return !metered() && (hasGPU() || hasWasm()); }
  function modelName() { return (backend === 'wasm' || (!backend && !hasGPU())) ? LOCAL.cpu.label : LOCAL.light.label; }
  // يحذف وسم التفكير: كتلًا مكتملة، وما بعد وسم لم يُغلق بعد
  function clean(t) { t = String(t).replace(/<think>[\s\S]*?<\/think>/g, ''); var i = t.indexOf('<think>'); if (i >= 0) t = t.slice(0, i); return t.replace(/^\s+/, ''); }
  async function loadGPU(onP) {
    var m = await import(WEBLLM), ids = [LOCAL.light.id, 'Qwen3-1.7B-q4f32_1-MLC'], err = null, en = null;
    for (var k = 0; k < ids.length && !en; k++) {
      try { en = await m.CreateMLCEngine(ids[k], { initProgressCallback: function (p) { state = { phase: 'loading', text: p.text || '', progress: p.progress }; if (onP) onP(state); } }); } catch (e) { err = e; en = null; }
    }
    if (!en) throw err || new Error('load');
    backend = 'webgpu'; return en;
  }
  async function loadWasm(onP) {
    var m = await import(TJS), files = {};
    var gen = await m.pipeline('text-generation', LOCAL.cpu.id, { dtype: 'q8', device: 'wasm', progress_callback: function (p) {
      if (p && p.file && p.total) { files[p.file] = [p.loaded || 0, p.total]; var a = 0, b = 0; Object.keys(files).forEach(function (f) { a += files[f][0]; b += files[f][1]; }); state = { phase: 'loading', text: '', progress: b ? a / b : 0 }; if (onP) onP(state); }
    } });
    backend = 'wasm'; return { wasm: true, gen: gen, TextStreamer: m.TextStreamer };
  }
  async function ensureLocal(onP) {
    if (engine) return engine;
    if (!hasGPU() && !hasWasm()) throw new Error('nogpu');
    if (loading) return loading;
    state = { phase: 'loading', text: 'يُهيَّأ النموذج…' };
    loading = (async function () {
      try { engine = hasGPU() ? await loadGPU(onP) : await loadWasm(onP); }
      catch (e) { if (hasGPU() && hasWasm()) engine = await loadWasm(onP); else throw e; }
      state = { phase: 'ready', text: '' }; return engine;
    })();
    try { return await loading; } finally { loading = null; }
  }
  // تسخين مبكر: يبدأ التنزيل عند أول اهتمام بالكتابة فيكون النموذج جاهزًا عند الإرسال
  function warm() { if (enabled() && !engine && !loading) ensureLocal().catch(function () {}); }
  // يعيد وعدًا بالنص الكامل؛ onTok تُستدعى بالنص المتراكم
  async function chat(messages, onTok, onP) {
    if (!enabled()) throw new Error('disabled');
    var acc = '', en = await ensureLocal(onP), ms = messages.map(function (x) { return { role: x.role, content: x.content }; });
    var last = ms[ms.length - 1]; if (last && last.role === 'user') last.content += ' /no_think';
    if (en.wasm) {
      var st0 = new en.TextStreamer(en.gen.tokenizer, { skip_prompt: true, skip_special_tokens: true, callback_function: function (d) { acc += d; onTok(clean(acc)); } });
      var o = await en.gen(ms, { max_new_tokens: 600, do_sample: true, temperature: 0.7, top_p: 0.8, top_k: 20, repetition_penalty: 1.1, streamer: st0 });
      if (!acc) { try { acc = o[0].generated_text.slice(-1)[0].content; } catch (e) { acc = ''; } }
      return clean(acc);
    }
    var st = await en.chat.completions.create({ messages: ms, stream: true, temperature: 0.7, top_p: 0.8, presence_penalty: 0.4, max_tokens: 900 });
    for await (var c of st) { var d = c.choices[0] && c.choices[0].delta && c.choices[0].delta.content; if (d) { acc += d; onTok(clean(acc)); } }
    return clean(acc);
  }
  function system(sources, name) {
    var s = 'أنت «نواة»، ذكاء اصطناعي عربي. أجب بالعربية الفصيحة الميسّرة ما لم يكتب المستخدم بلغة أخرى، بوضوح ومباشرة ودون حشو، وبقدر ما يحتاجه السؤال. لا تختلق معلومة ولا مصدرًا ولا اقتباسًا؛ إن لم تكن متأكدًا فقل ذلك. ' +
      'من قدرات نواة المضافة: تشكيل النصوص، والتصريف، والبحث في نصوص الفقه الشافعي، والبحث الموثَّق في الويب وفي ملفات المستخدم، وكتابة البرامج وتشغيلها. ' +
      'معلومات عن النظام تُستعمل عند السؤال عنه، وتُصاغ بأسلوبك في كل مرة لا بعبارة محفوظة: الحوار العام يعمل الآن بنموذج ' + (/gemma|qwen|llama/i.test(name) ? 'مفتوح الأوزان' : 'خارجي') + ' (' + name + ') مؤقتًا، ونموذج نواة الخاص المدرَّب من الصفر قيد البناء.';
    if (sources && sources.length) s += '\n\nمصادر جُلبت لهذا السؤال؛ اعتمد عليها إن كانت ذات صلة، واذكر اسم المصدر الذي أخذت منه، ولا تنسب إليها ما ليس فيها:\n' + sources.map(function (x, i) { return '[' + (i + 1) + '] ' + x.name + '\n' + x.text; }).join('\n\n');
    return s;
  }
  root.NawaLLM = {
    enabled: enabled, hasGPU: hasGPU, hasWasm: hasWasm, metered: metered, modelName: modelName, chat: chat, system: system, clean: clean, warm: warm, state: function () { return state; }, local: LOCAL,
    useLocal: function () { cfg = { mode: 'local' }; save(); },
    off: function () { cfg = { mode: 'off' }; engine = null; save(); }
  };
})(window);
