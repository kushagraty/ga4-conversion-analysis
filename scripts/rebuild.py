"""Run from any directory. Requires the included fixed GA4 snapshot."""
from pathlib import Path
import subprocess,sys,json,base64,re
root=Path(__file__).resolve().parents[1]
for step in ['build','test_sessions','verify','powerbi','dashboard','brief']:
 subprocess.run([sys.executable,str(root/'scripts'/(step+'.py'))],cwd=root,check=True)
model=json.loads((root/'powerbi/Conversion.SemanticModel/model.bim').read_text(encoding='utf8'))['model']
expr=''.join(model['tables'][0]['partitions'][0]['source']['expression'])
assert base64.b64decode(re.search(r'Binary.FromText\("([^"]+)"',expr)[1])==(root/'outputs/funnel.csv').read_bytes()
print('Embedded CSV verified.',len(model['tables'][0]['measures']),'DAX measures.')
