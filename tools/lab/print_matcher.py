import os, subprocess, shutil
from huggingface_hub import hf_hub_download
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); subprocess.run(['7z', 'x', '-y', '-o' + out, p], capture_output=True)
print(open(out + '/full_bundle_plain/morph_matcher.js', encoding='utf-8').read())
