# التجربة ١٣: هل تنفع أوزان نواة محوِّلَ تمثيلٍ (بلا توليد) في «جمع الطرق»؟ المهمة: متن حديث → روايته الأخرى («وفي رواية: «…»» في أمثلة التخريج) بين مرشَّحات كثيرة.
# الأساس: BM25 وn-غرامات الحروف. النموذج: متوسط الحالات الخفية، ثم (أ) جيب تمام خام (ب) تبييض PCA بلا إشراف (ج) رأس خطي مدرَّب على المعالج بالانحدار الحرفي ridge على أزواج التدريب؛ ثم دمج بالرتب.
# المجموعة الصعبة: تداخل كلمات الزوج < 0.25 (رواية بالمعنى) حيث يفشل المعجمي. التشغيل: lab-cpu (CHARS=1 تجريبي سريع).
import collections, hashlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import variant_lib as V
from nawa_np import NawaNP
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download
T0 = time.time(); TK = os.environ.get('HF_TOKEN'); SMOKE = os.environ.get('CHARS') == '1'; OUT = '/tmp/e13'; os.makedirs(OUT, exist_ok=True)
TRAIN_N, TEST_N, DIST_N = (60, 40, 150) if SMOKE else (int(os.environ.get('E13_TRAIN') or 800), int(os.environ.get('E13_TEST') or 0), int(os.environ.get('E13_DIST') or 1200))
MAXTOK = 64; REPOS = (os.environ.get('E13_REPOS') or 'kaledgmal/nawa-L9,kaledgmal/nawa-L3r').split(','); BUDGET = float(os.environ.get('E13_BUDGET_MIN') or 100) * 60
dl = lambda repo, fp, typ='model': hf_hub_download(repo, fp, repo_type=typ, token=TK, local_dir=OUT + '/' + repo.split('/')[1])
def pairs_of(fp):
    out, seen = [], set()
    for ln in open(dl('kaledgmal/nawa-books-private', fp, 'dataset'), encoding='utf8'):
        try: r = json.loads(ln)
        except Exception: continue
        p = V.extract_pair(r['text'])
        if p and V.norm(p[0]) not in seen: seen.add(V.norm(p[0])); out.append(p)
    return out
held = pairs_of('musnad/takhrij_sft_held.jsonl'); train_all = pairs_of('musnad/takhrij_sft.jsonl')
print('أزواج المحجوز', len(held), '| أزواج التدريب', len(train_all), flush=True)
if not TEST_N: TEST_N = len(held)   # الاختبار الكامل: كل المحجوز فقط (لم يره النموذج في الضبط)
h = lambda s: int(hashlib.md5(s.encode()).hexdigest(), 16)
test = held[:TEST_N]; src = 'محجوز'
if len(test) < TEST_N:
    extra = [p for p in train_all if h(p[0]) % 5 == 0][:TEST_N - len(test)]; test += extra; src = 'محجوز + %d من التدريب (قد يكون النموذج رآها)' % len(extra)
used = {V.norm(p[0]) for p in test}; train = [p for p in train_all if V.norm(p[0]) not in used][:TRAIN_N]
rest = [p for p in train_all if V.norm(p[0]) not in used][TRAIN_N:]; rng = np.random.default_rng(7); rng.shuffle(rest)
dist = [t for p in rest[:DIST_N] for t in p][:DIST_N]
cands = [p[1] for p in test] + dist; gold = np.arange(len(test)); Q = [p[0] for p in test]
jac = np.array([V.jaccard(*p) for p in test]); hard = jac < 0.25
print('اختبار', len(test), '(', src, ') | مرشَّحات', len(cands), '| تدريب', len(train), '| صعب', int(hard.sum()), '| وسط التداخل', round(float(np.median(jac)), 3), flush=True)
def rep(S): r = V.ranks_of_gold(S, gold); return dict(all=V.metrics(r), hard=V.metrics(r[hard]) if hard.any() else None)
res = {'بيانات': dict(test=len(test), cands=len(cands), train=len(train), hard=int(hard.sum()), source=src)}
S_bm = V.BM25(cands).scores; Sbm = np.stack([S_bm(q) for q in Q]); Sng = V.ngram_scores(Q, cands)
res['BM25'] = rep(Sbm); res['n-غرامات الحروف'] = rep(Sng); res['BM25+n-غرامات'] = rep(V.rrf(Sbm, Sng))
print('أساس', json.dumps({k: res[k] for k in ('BM25', 'n-غرامات الحروف', 'BM25+n-غرامات')}, ensure_ascii=False), flush=True)
def cos(A, B): A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9); B = B / (np.linalg.norm(B, axis=1, keepdims=True) + 1e-9); return A @ B.T
for repo in REPOS:
    if time.time() - T0 > BUDGET: print('انتهت الميزانية قبل', repo, flush=True); break
    cj = json.load(open(dl(repo, 'nawa_lm.json'))); tok = Tokenizer.from_file(dl(repo, 'tokenizer.json')); z = np.load(dl(repo, 'nawa_lm.npz'))
    m = NawaNP({k: z[k] for k in z.files}, dict(d=cj['d'], L=cj['L'], H=cj['H'], T=cj['T'])); del z; tag = repo.split('/')[1]; t1 = time.time(); nt = 0
    def emb(texts, name):
        global nt
        out = np.zeros((len(texts), cj['d']), np.float32)
        for i, t in enumerate(texts):
            ids = tok.encode(t).ids[:MAXTOK]; nt += len(ids); out[i] = m.embed(ids)
            if (i + 1) % 250 == 0: print('  ', tag, name, i + 1, '/', len(texts), round(nt / (time.time() - t1), 1), 'رمز/ث', flush=True)
        return out
    Etq, Etv = emb([p[0] for p in train], 'تدريب-سؤال'), emb([p[1] for p in train], 'تدريب-رواية'); Eq, Ec = emb(Q, 'اختبار-سؤال'), emb(cands, 'مرشَّحات')
    print(tag, 'خطوة', cj.get('step'), 'تضمين', nt, 'رمز في', int(time.time() - t1), 'ث =', round(nt / (time.time() - t1), 1), 'رمز/ث', flush=True)
    R = {'خام': rep(cos(Eq, Ec))}
    fit = np.vstack([Ec, Etq, Etv]); mu = fit.mean(0); U, s, Vt = np.linalg.svd(fit - mu, full_matrices=False)
    for k in (64, 256):
        P = Vt[:k].T / (s[:k] / np.sqrt(len(fit)) + 1e-6); R['تبييض k=%d' % k] = rep(cos((Eq - mu) @ P, (Ec - mu) @ P))
    # رأس خطي: يحوّل تمثيل السؤال إلى تمثيل روايته (ridge)، يُختار λ على ٢٠٪ من أزواج التدريب
    A, B = Etq - mu, Etv - mu; nv = max(len(A) // 5, 10); Av, Bv, At, Bt = A[:nv], B[:nv], A[nv:], B[nv:]; best = None; sc = float((At ** 2).sum() / len(At) / A.shape[1])
    for lam in (0.1, 1, 10, 100):
        W = np.linalg.solve(At.T @ At + lam * sc * len(At) * np.eye(A.shape[1], dtype=np.float32), At.T @ Bt); r = V.ranks_of_gold(cos(Av @ W, Bv), np.arange(len(Av))); mrr = float((1 / r).mean())
        if best is None or mrr > best[0]: best = (mrr, lam, W)
    W = np.linalg.solve(A.T @ A + best[1] * sc * len(A) * np.eye(A.shape[1], dtype=np.float32), A.T @ B); Sr = cos((Eq - mu) @ W, Ec - mu); R['رأس ridge λ=%g' % best[1]] = rep(Sr)
    kb = max((k for k in R if k.startswith('تبييض')), key=lambda k: R[k]['all']['mrr']); Sw = cos((Eq - mu) @ (Vt[:int(kb.split('=')[1])].T / (s[:int(kb.split('=')[1])] / np.sqrt(len(fit)) + 1e-6)), (Ec - mu) @ (Vt[:int(kb.split('=')[1])].T / (s[:int(kb.split('=')[1])] / np.sqrt(len(fit)) + 1e-6)))
    R['BM25+n-غرامات+' + kb] = rep(V.rrf(Sbm, Sng, Sw)); R['BM25+n-غرامات+ridge'] = rep(V.rrf(Sbm, Sng, Sr)); R['BM25+n-غرامات+' + kb + '+ridge'] = rep(V.rrf(Sbm, Sng, Sw, Sr)); res[tag] = R
    print('نتيجة التجربة ١٣', tag, json.dumps(R, ensure_ascii=False), flush=True)
    Sf = V.rrf(Sbm, Sng, Sw, Sr); rb, rf = V.ranks_of_gold(Sbm, gold), V.ranks_of_gold(Sf, gold); shown = 0
    for i in np.where(hard & (rb > 1) & (rf == 1))[0][:3]:
        print('\n## ', tag, 'حالة صعبة: BM25 رتّب الصحيحة', int(rb[i]), 'والدمج الأول | تداخل', round(float(jac[i]), 2), '\nالمتن:', Q[i][:180], '\nالرواية:', cands[i][:180], '\nأول نتيجة BM25:', cands[int(Sbm[i].argmax())][:180]); shown += 1
    del m
print('\nزمن كلي', int(time.time() - T0), 'ث', flush=True)
