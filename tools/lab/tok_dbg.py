import os, tokenizers
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download as H
print('tokenizers', tokenizers.__version__, tokenizers.__file__, flush=True)
tk = Tokenizer.from_file(H('kaledgmal/nawa-L1', 'tokenizer.json', token=os.environ.get('HF_TOKEN')))
print(type(tk), [m for m in dir(tk) if not m.startswith('_')], flush=True)
