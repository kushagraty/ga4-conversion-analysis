"""Optional online validation. Download public schemas only, no project data is uploaded."""
import json,re,urllib.parse as url,urllib.request
from pathlib import Path
from jsonschema import Draft7Validator
from referencing import Registry
from referencing.jsonschema import DRAFT7
root=Path(__file__).resolve().parents[1]/'powerbi'
files=[json.loads(f.read_text(encoding='utf8')) for f in root.rglob('*') if f.suffix in ('.json','.pbip','.pbir','.pbism')]
schemas={}
def visit(u):
    if u in schemas:return
    assert u.startswith('https://developer.microsoft.com/json-schemas/')
    with urllib.request.urlopen(u,timeout=45) as response:t=response.read().decode('utf-8-sig')
    d=schemas[u]=json.loads(t)
    schemas[d.get('$id',u)]=d
    for ref in re.findall(r'"\$ref"\s*:\s*"([^"#]+)',t): visit(url.urljoin(u,ref))
for f in files:visit(f['$schema'])
reg=Registry().with_resources((k,DRAFT7.create_resource(v)) for k,v in schemas.items())
for f in files:Draft7Validator(schemas[f['$schema']],registry=reg).validate(f)
model=json.loads((root/'Conversion.SemanticModel/model.bim').read_text())['model']
names={t['name']:{col['name'] for col in t['columns']+t.get('measures',[])} for t in model['tables']}
for f in files:
    for state in f.get('visual',{}).get('query',{}).get('queryState',{}).values():
        for projection in state['projections']:
            t,c=projection['queryRef'].split('.')
            assert c in names[t],(t,c)
print(len(files),'valid PBIP/PBIR metadata files; visual fields resolved. Does not execute M or DAX.')
