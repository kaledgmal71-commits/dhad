import os
from huggingface_hub import HfApi
a = HfApi(token=os.environ['HF_TOKEN'])
a.create_repo('kaledgmal/aljami-derived', repo_type='dataset', private=True, exist_ok=True)
a.upload_folder(folder_path='/tmp/out2/full', path_in_repo='full', repo_id='kaledgmal/aljami-derived',
                repo_type='dataset', commit_message='full tables for training (judgments, ilal, takhrij, groups, books)')
a.upload_folder(folder_path='/tmp/out2/compact', path_in_repo='compact', repo_id='kaledgmal/aljami-derived',
                repo_type='dataset', commit_message='compact numbers-only indexes for Miyar')
print('uploaded')
