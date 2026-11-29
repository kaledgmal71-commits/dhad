# التجربة ٨ (تُنفَّذ داخل train.py بمتغير LAB): تقطير تسلسلي. معلّم مفتوح الأوزان (Qwen3-8B) يولّد سؤالًا وجوابًا مركّبًا من مقطع مكتبتنا؛
# ولا يُقبل إلا ما اجتاز المدقّق: كل اقتباس بين «» يجب أن يكون نصًّا حرفيًّا في المقطع (بعد التطبيع)، وللجواب عزو، وطوله معقول.
# المخرج: distill.jsonl في مستودع البيانات الخاص kaledgmal/nawa-sft، ويدخل ضبط نموذجنا الصغير. المعلّم لا يدخل المنتج.
import os, re, json, struct, zlib, random, sys, torch
from huggingface_hub import hf_hub_download, HfApi
from transformers import AutoTokenizer, AutoModelForCausalLM
TOK = os.environ['HF_TOKEN']; N_PER = int(os.environ.get('DISTILL_N', '600')); SH = ['fiqh', 'hadith', 'tafsir', 'rijal', 'lugha', 'ilal']
_M = re.compile('[ً-ْـ]')
def nz(s): return re.sub(r'\s+', ' ', _M.sub('', s)).strip()
rnd = random.Random(7); passages = []
for sh in SH:
    cix = open(hf_hub_download('kaledgmal/nawa-corpus', f'nawa_{sh}.cix', repo_type='dataset', token=TOK), 'rb').read(); N = len(cix) // 4 - 1
    offs = struct.unpack('<%dI' % (N + 1), cix); chk = open(hf_hub_download('kaledgmal/nawa-corpus', f'nawa_{sh}.chk', repo_type='dataset', token=TOK), 'rb')
    for i in rnd.sample(range(N), N_PER * 2):
        chk.seek(offs[i]); b = chk.read(offs[i + 1] - offs[i]); ml = b[0] | (b[1] << 8); m = b[2:2 + ml].decode('utf8').split('\x1f'); t = zlib.decompress(b[2 + ml:]).decode('utf8')
        if len(t) >= 350: passages.append(dict(sh=sh, title=m[0], author=m[1], page=m[4], text=t))
        if sum(1 for p in passages if p['sh'] == sh) >= N_PER: break
print('مقاطع', len(passages), flush=True)
name = 'Qwen/Qwen3-8B'; tk = AutoTokenizer.from_pretrained(name); tk.padding_side = 'left'
m = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.float16, device_map='auto'); m.eval()
INS = ('أمامك مقطع من كتاب تراثي. اكتب سؤالًا طبيعيًّا يجيب عنه هذا المقطع، ثم جوابًا موجزًا مركّبًا بأسلوبك من المقطع وحده، '
       'وانقل فيه الألفاظ الحاسمة حرفيًّا بين « » كما وردت. لا تضف معلومة ليست في المقطع. الصيغة:\nالسؤال: ...\nالجواب: ...')
def cite(p): return p['title'] + (' — ' + p['author'] if p['author'] else '') + ('، ' + p['page'] if p['page'] else '')
out = []; stats = dict(total=0, ok=0, noquote=0, badquote=0, fmt=0)
B = 8
for i in range(0, len(passages), B):
    batch = passages[i:i + B]
    prompts = [tk.apply_chat_template([dict(role='user', content=INS + '\n\nالمقطع:\n' + p['text'][:1400])], tokenize=False, add_generation_prompt=True, enable_thinking=False) for p in batch]
    ids = tk(prompts, return_tensors='pt', padding=True).to(m.device)
    with torch.no_grad(): g = m.generate(**ids, max_new_tokens=260, do_sample=False)
    for p, o in zip(batch, g):
        txt = tk.decode(o[ids['input_ids'].shape[1]:], skip_special_tokens=True); stats['total'] += 1
        mm = re.search(r'السؤال:\s*(.+?)\s*الجواب:\s*(.+)', txt, re.S)
        if not mm: stats['fmt'] += 1; continue
        q, a = mm.group(1).strip(), mm.group(2).strip(); qs = re.findall(r'«([^»]{6,})»', a)
        if not qs: stats['noquote'] += 1; continue
        src = nz(p['text'])
        if not all(nz(x) in src for x in qs): stats['badquote'] += 1; continue
        stats['ok'] += 1
        out.append(dict(task='synth', source=cite(p), shard=p['sh'], messages=[dict(role='system', content='أجب من المصادر المعطاة فقط. انقل النص المنسوب حرفيًا مع العزو، وإن لم تجد الدليل فقل إنك لم تجده.'), dict(role='user', content='المصدر:\n' + p['text'][:1400] + '\n\nالسؤال: ' + q), dict(role='assistant', content=a + '\n— ' + cite(p))]))
    if (i // B) % 20 == 0: print('تقدّم', i, stats, flush=True)
print('نتيجة التجربة ٨', json.dumps(stats), flush=True)
open(OUT + '/distill.jsonl', 'w', encoding='utf8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in out))
json.dump(stats, open(OUT + '/lab_e8.json', 'w'))
HfApi(token=TOK).upload_file(path_or_fileobj=OUT + '/distill.jsonl', path_in_repo='distill.jsonl', repo_id='kaledgmal/nawa-sft', repo_type='dataset'); print('رُفع distill.jsonl', len(out), flush=True)
