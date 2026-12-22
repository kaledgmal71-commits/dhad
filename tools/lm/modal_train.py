# تشغيل تدريب نواة على Modal (رصيد مجاني شهري، المحاسبة بالثانية). يطابق منطق كيرنل Kaggle: تجهيز المتن ثم train.py بالمتغيرات نفسها.
# الاستعمال (من GitHub Actions): modal run tools/lm/modal_train.py --env-json '{"PRESET":"base","HOURS":"4","HF_REPO":"kaledgmal/nawa-L2", ...}'
# الأسرار (MODAL_TOKEN_ID وMODAL_TOKEN_SECRET) في بيئة الأمر لا في المستودع؛ وHF_TOKEN يُمرَّر داخل env.
import json, os, subprocess
import modal

app = modal.App('nawa-lm')
image = (modal.Image.debian_slim(python_version='3.12').apt_install('git', 'curl')
         .pip_install('torch', 'numpy', 'tokenizers<1', 'datasets', 'huggingface_hub', 'zstandard'))
GPU = os.environ.get('NAWA_MODAL_GPU', 'A10G')   # A10G: ٢٤ جيجابايت وbf16؛ أرخص منه T4 وأقوى A100

# سر Modal يحمل HF_TOKEN (يُنشأ مرة واحدة في Modal)؛ اسمه في NAWA_MODAL_SECRET. غيابه يُبقي المسار القديم (HF_TOKEN داخل env من GitHub).
SECRETS = [modal.Secret.from_name(os.environ['NAWA_MODAL_SECRET'])] if os.environ.get('NAWA_MODAL_SECRET') else []
TIMEOUT = int(float(os.environ.get('NAWA_MODAL_HOURS', '6')) * 3600)

@app.function(image=image, gpu=GPU, timeout=TIMEOUT, secrets=SECRETS)
def run(env: dict):
    def sh(c):
        print('$', c.split('|')[0][:100], flush=True); subprocess.run(c, shell=True, check=True)
    sh('rm -rf /root/dhad && git clone -q --depth 1 https://github.com/kaledgmal71-commits/dhad.git /root/dhad')
    e = dict(os.environ, DATA='/tmp/data', OUT='/tmp/ckpt', **{k: str(v) for k, v in env.items()})
    sft = str(env.get('SFT', '')) not in ('', '0')
    if sft: e['SFT'] = '1'
    else: e.pop('SFT', None)
    def go(c):
        print('$', c, flush=True); subprocess.run(c, shell=True, check=True, env=e)
    sh('nvidia-smi -L || true')
    if not sft: go('python3 /root/dhad/tools/lm/prep.py')
    go('python3 /root/dhad/tools/lm/train.py')

@app.local_entrypoint()
def main(env_json: str = '{}'):
    run.remote(json.loads(env_json))
