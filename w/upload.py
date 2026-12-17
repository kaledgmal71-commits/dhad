import os
from huggingface_hub import HfApi
a = HfApi(token=os.environ['HF_TOKEN'])
a.create_repo('kaledgmal/aljami-derived', repo_type='dataset', private=True, exist_ok=True)
a.upload_folder(folder_path='/tmp/out', repo_id='kaledgmal/aljami-derived', repo_type='dataset', commit_message='narrators and chain adjacency')
print('uploaded')
