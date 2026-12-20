import os; os.environ['REPOS'] = 'kaledgmal/nawa-lm-lab,kaledgmal/nawa-L2,kaledgmal/nawa-L1,kaledgmal/nawa-lm-base,kaledgmal/nawa-lm,kaledgmal/nawa-lm-base-muon,kaledgmal/nawa-L3r'; os.environ['APPLY'] = '1'
exec(open('tools/lab/hf_prune_safe.py', encoding='utf8').read())
