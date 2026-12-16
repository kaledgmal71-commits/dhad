# سكربت تدريب نموذج نواة على Kaggle (يُدفع بواسطة GitHub Actions). القيم __X__ تُستبدل عند الدفع فقط؛ لا أسرار في المستودع.
import os, subprocess
def sh(c): print('$', c.split('|')[0][:100], flush=True); subprocess.run(c, shell=True, check=True)
sh('nvidia-smi -L || true')
sh('pip -q install "tokenizers<1" datasets huggingface_hub 2>&1 | tail -1')
sh('rm -rf /kaggle/working/dhad && git clone -q --depth 1 https://github.com/kaledgmal71-commits/dhad.git /kaggle/working/dhad')
os.makedirs('/kaggle/temp', exist_ok=True)
os.environ.update(DATA='/kaggle/temp/data', OUT='/kaggle/temp/ckpt', PRESET='__PRESET__', HOURS='__HOURS__', HF_TOKEN='__HF__', CENTURIES='__CENT__', WIKI_DOCS='__WIKI__', MAX_STEPS='__STEPS__', HF_REPO='__REPO__', JAMI_SFT='__JAMI__', INIT_REPO='__INIT__', JAMI_REP='__JREP__', LAB='__LAB__', MUON='__MUON__', LIB='__LIB__')
SFT = '__SFT__' not in ('', '0')   # وضع الضبط: يتخطّى تجهيز المتن ويُدرِّب على nawa-sft
if SFT: os.environ['SFT'] = '1'
if not SFT: sh('python3 /kaggle/working/dhad/tools/lm/prep.py')
sh('python3 /kaggle/working/dhad/tools/lm/train.py')
