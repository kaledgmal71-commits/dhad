# خادم نواة. POST /ask  {messages:[{role,content}], max_tokens}  → بث SSE: {"t":"s","sources":[...]} ثم {"t":"d","x":"نص"} مرارًا ثم {"t":"f","text":"النص بعد التحقق","dropped":n}
import os, re, json, sqlite3, zlib, time, asyncio, threading, glob
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from common import tokens, norm_text
DATA = '/tmp/corpus'; os.makedirs(DATA, exist_ok=True)
CORPUS_REPO = os.environ.get('CORPUS_REPO', 'kaledgmal/nawa-corpus'); TOK = os.environ.get('HF_TOKEN')
SURAH = 'الفاتحة،البقرة،آل عمران،النساء،المائدة،الأنعام،الأعراف،الأنفال،التوبة،يونس،هود،يوسف،الرعد،إبراهيم،الحجر،النحل،الإسراء،الكهف،مريم،طه،الأنبياء،الحج،المؤمنون،النور،الفرقان،الشعراء،النمل،القصص،العنكبوت،الروم،لقمان،السجدة،الأحزاب،سبأ،فاطر،يس،الصافات،ص،الزمر،غافر،فصلت،الشورى،الزخرف،الدخان،الجاثية،الأحقاف،محمد،الفتح،الحجرات،ق،الذاريات،الطور،النجم،القمر،الرحمن،الواقعة،الحديد،المجادلة،الحشر،الممتحنة،الصف،الجمعة،المنافقون،التغابن،الطلاق،التحريم،الملك،القلم،الحاقة،المعارج،نوح،الجن،المزمل،المدثر،القيامة،الإنسان،المرسلات،النبأ،النازعات،عبس،التكوير،الانفطار،المطففين،الانشقاق،البروج،الطارق،الأعلى،الغاشية،الفجر،البلد،الشمس،الليل،الضحى،الشرح،التين،العلق،القدر،البينة،الزلزلة،العاديات،القارعة،التكاثر،العصر،الهمزة،الفيل،قريش،الماعون،الكوثر،الكافرون،النصر،المسد،الإخلاص،الفلق،الناس'.split('،')
state = {'shards': {}, 'llm': None, 'ready': False, 'err': '', 'loading': 'بدء'}
QURAN = json.load(open(os.path.join(os.path.dirname(__file__), 'quran.json'), encoding='utf8'))
QIDX = {}; QTXT = []
for i, v in enumerate(QURAN):
    tk = tokens(v[2]); QTXT.append(' '.join(norm_text(v[2]).split()))
    for w in set(tk): QIDX.setdefault(w, []).append(i)
QNORM_ALL = ' '.join(' '.join(re.findall('[ء-ي]+', norm_text(v[2]))) for v in QURAN)
import math
def quran_search(q, k=3):
    qt = [t for t in set(tokens(q)) if t in QIDX]; sc = {}
    N = len(QURAN)
    for t in qt:
        p = QIDX[t]; idf = math.log(1 + (N - len(p) + .5) / (len(p) + .5))
        for i in p: sc[i] = sc.get(i, 0) + idf
    top = sorted(sc.items(), key=lambda x: -x[1])[:k]
    return [(i, s) for i, s in top if s >= 6]   # حدّ أدنى للصلة
def load_all():
    try:
        from huggingface_hub import hf_hub_download, list_repo_files
        state['loading'] = 'تنزيل المكتبة'
        for f in sorted(x for x in list_repo_files(CORPUS_REPO, repo_type='dataset', token=TOK) if x.endswith('.db')):
            p = hf_hub_download(CORPUS_REPO, f, repo_type='dataset', token=TOK, local_dir=DATA)
            db = sqlite3.connect(f'file:{p}?mode=ro', uri=True, check_same_thread=False)
            state['shards'][f[len('nawa_'):-3]] = db
        state['loading'] = 'تحميل النموذج'
        from llama_cpp import Llama
        state['llm'] = Llama(model_path='/models/m.gguf', n_ctx=4096, n_threads=int(os.environ.get('THREADS', 2)), n_batch=512, verbose=False)
        state['ready'] = True; state['loading'] = ''
    except Exception as e:
        state['err'] = repr(e)[:300]; state['loading'] = 'فشل'
threading.Thread(target=load_all, daemon=True).start()
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
STOPQ = set('ما هو هي هل حكم الفرق بين من في على عن الي الى كيف لماذا متي اين هذا هذه ذلك التي الذي'.split())
def corpus_search(q, per=6):
    tk = [t for t in tokens(q) if t not in STOPQ and len(t) > 1]
    if not tk: return []
    m = ' OR '.join(f'"{t}"' for t in dict.fromkeys(tk))
    out = []
    for name, db in state['shards'].items():
        try:
            rows = db.execute('SELECT rowid, bm25(f) FROM f WHERE f MATCH ? ORDER BY bm25(f) LIMIT ?', (m, per)).fetchall()
        except Exception: continue
        for rid, sc in rows:
            c = db.execute('SELECT c.page, c.head, c.txt, b.title, b.author, b.date FROM chunks c JOIN books b ON b.id=c.book WHERE c.id=?', (rid,)).fetchone()
            if not c: continue
            txt = zlib.decompress(c[2]).decode('utf8'); nt = set(tokens(txt))
            cov = sum(1 for t in tk if t in nt) / len(tk)
            out.append({'score': -sc + 12 * cov, 'cov': cov, 'name': f'{c[3]} — {c[4]}' + (f'، {c[1]}' if c[1] else '') + (f'، {c[0]}' if c[0] else ''), 'text': txt, 'shard': name})
    out.sort(key=lambda x: -x['score'])
    # تنويع: لا أكثر من مقطعين من كتاب واحد
    res, cnt = [], {}
    for o in out:
        k = o['name'].split(' — ')[0]
        if cnt.get(k, 0) >= 2: continue
        cnt[k] = cnt.get(k, 0) + 1; res.append(o)
    return res
SYSTEM = ('أنت «نواة»: مساعد متخصص في العلوم الشرعية واللغة العربية، تجيب بالعربية الفصيحة الواضحة بأسلوب عالم متأنٍّ لا يتكلف. '
  'اعتمد على «المصادر» المرفقة بالأرقام فقط في كل ما تنسبه إلى القرآن أو الحديث أو العلماء، واذكر رقم المصدر [١] بعد كل معلومة أخذتها منه. '
  'إذا اقتبست نصًّا فضعه بين « » حرفيًّا كما ورد في المصدر دون تغيير. لا تُنشئ آية ولا حديثًا ولا قول عالم من ذاكرتك. '
  'إن لم تجد في المصادر ما يجيب فقل بصراحة إنك لم تجد ذلك في المكتبة، ثم أجب بما هو معروف من أصول العلم مع التصريح بأنه من غير المصادر المرفقة. '
  'في المسائل الفقهية اعرض أقوال المذاهب كما في المصادر ولا تُصدر فتوى شخصية، ونبّه إلى سؤال أهل العلم في الحالات الخاصة. اجعل الجواب مباشرًا وموجزًا.')
def build_messages(msgs, srcs):
    ctx = '\n\n'.join(f'[{i+1}] {s["name"]}\n{s["text"][:900]}' for i, s in enumerate(srcs))
    hist = [m for m in msgs if m['role'] in ('user', 'assistant')][-6:]
    last = hist[-1]['content'] if hist else ''
    hist = hist[:-1]
    return [{'role': 'system', 'content': SYSTEM + ('\n\nالمصادر:\n' + ctx if srcs else '\n\nلم تُسترجع مصادر لهذا السؤال.')}] + hist + [{'role': 'user', 'content': last}]
def verify(text, srcs):
    bank = ' '.join(' '.join(re.findall('[ء-ي]+', norm_text(s['text']))) for s in srcs) + ' ' + QNORM_ALL
    dropped = 0
    def chk(m):
        nonlocal dropped
        q = ' '.join(re.findall('[ء-ي]+', norm_text(m.group(1))))
        if len(q.split()) < 4 or q in bank: return m.group(0)
        dropped += 1; return '[حُذف نص منسوب لم يثبت في المصادر]'
    return re.sub(r'[«﴿]([^»﴾]{10,}?)[»﴾]', chk, text), dropped
lock = asyncio.Lock(); waiting = 0
@app.get('/health')
def health():
    return {'ready': state['ready'], 'loading': state['loading'], 'err': state['err'], 'shards': list(state['shards'])}
@app.post('/ask')
async def ask(req: Request):
    global waiting
    if not state['ready']: return JSONResponse({'error': 'loading', 'detail': state['loading'] or state['err']}, status_code=503)
    body = await req.json(); msgs = body.get('messages') or []
    if not msgs: return JSONResponse({'error': 'empty'}, status_code=400)
    if waiting >= 3: return JSONResponse({'error': 'busy'}, status_code=503)
    waiting += 1
    q = next((m['content'] for m in reversed(msgs) if m['role'] == 'user'), '')[:600]
    async def gen():
        global waiting
        try:
            async with lock:
                srcs = []
                for i, s in quran_search(q): srcs.append({'name': f'القرآن الكريم — سورة {SURAH[QURAN[i][0]-1]}، الآية {QURAN[i][1]}', 'text': QURAN[i][2], 'shard': 'quran'})
                srcs += corpus_search(q)[:4]
                srcs = srcs[:5]
                yield 'data: ' + json.dumps({'t': 's', 'sources': [{'name': s['name'], 'text': s['text'][:900]} for s in srcs]}, ensure_ascii=False) + '\n\n'
                out = ''
                def run():
                    return state['llm'].create_chat_completion(messages=build_messages(msgs, srcs), max_tokens=int(body.get('max_tokens') or 450), temperature=0.3, top_p=0.9, repeat_penalty=1.05, stream=True)
                it = await asyncio.to_thread(run)
                def nxt():
                    try: return next(it)
                    except StopIteration: return None
                while True:
                    ch = await asyncio.to_thread(nxt)
                    if ch is None: break
                    d = ch['choices'][0]['delta'].get('content') or ''
                    if d: out += d; yield 'data: ' + json.dumps({'t': 'd', 'x': d}, ensure_ascii=False) + '\n\n'
                fin, n = verify(out, srcs)
                yield 'data: ' + json.dumps({'t': 'f', 'text': fin, 'dropped': n}, ensure_ascii=False) + '\n\n'
        finally:
            waiting -= 1
    return StreamingResponse(gen(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
