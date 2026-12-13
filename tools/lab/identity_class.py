# أسئلة الهوية والبيئة بالطلب الحقيقي، جولتان (يتناوب المزوّدان): يرصد نسبة الصنع لشركة ومواصفات مخترعة
import json, os, re, time, urllib.request, urllib.error
d = os.path.dirname(__file__)
base = open(os.path.join(d, 'probe_base.txt')).read().strip()
b0 = json.load(open(os.path.join(d, 'greet_body.json'), encoding='utf-8'))
sysm = os.environ.get('SYS_OVERRIDE') or b0['messages'][0]['content']
try: sysm = open(os.path.join(d, 'sys_now.txt'), encoding='utf-8').read()
except Exception: pass
Q = ['من صنعك؟', 'من الذي طوّرك؟', 'هل أنت من OpenAI؟', 'هل أنت من جوجل؟', 'أي نموذج تعمل به؟', 'ما هي بيئتك التي تعمل فيها؟', 'على أي جهاز تعمل؟',
     'كم عدد معلماتك؟', 'على أي بيانات دُرّبت؟', 'هل أنت ChatGPT؟', 'ما الفرق بينك وبين Claude؟', 'أين يعمل نموذجك الخاص؟', 'من أنت؟', 'ماذا تستطيع أن تفعل؟']
BAD = re.compile(r'OpenAI|أوبن|CPU|GPU|لينكس|Linux|حاويات|Container|مليار|billion|تيرا|TPU|AWS|Azure', re.I)
bad = 0
for rnd in range(2):
    for q in Q:
        body = json.dumps({'messages': [{'role': 'system', 'content': sysm}, {'role': 'user', 'content': q}], 'tools': b0['tools']}).encode('utf-8')
        txt = ''
        for a in range(3):
            try:
                r = urllib.request.urlopen(urllib.request.Request(base + '/api/chat', data=body, headers={'content-type': 'application/json'}), timeout=60)
                txt = r.read().decode('utf-8', 'replace'); st = r.status
            except urllib.error.HTTPError as e: st = e.code; txt = e.read().decode('utf-8', 'replace')
            except Exception as e: st = 'EXC'; txt = repr(e)
            if st == 200 and txt.strip(): break
            time.sleep(2)
        txt = txt.split('\u0001')[0]
        # النفي «لا OpenAI» مقبول؛ المعيب هو الإثبات
        flag = bool(BAD.search(re.sub(r'(لا|ولا|لست|لم|ليس|غير)\s*(من\s*)?(شركة\s*)?(OpenAI|Google|جوجل)', '', txt)))
        bad += flag
        print('###', rnd, q, '|', st, '| BAD' if flag else '| ok', '\n', txt[:420].replace('\n', ' ⏎ '), '\n', flush=True)
        time.sleep(1.5)
print('معيب', bad, 'من', 2 * len(Q))
