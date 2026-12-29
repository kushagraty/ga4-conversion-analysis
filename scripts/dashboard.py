import csv,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def load(n):
 return [{k:(v if k in ['device','channel','cohort'] else float(v) if v else None) for k,v in r.items()} for r in csv.DictReader(open(root/'outputs'/(n+'.csv')))]
(root/'Dashboard.html').write_text((root/'scripts/template.html').read_text(encoding='utf8').replace('/*RESULTS*/',json.dumps({k:load(k) for k in ['funnel','mix','audit']},separators=(',',':'))),encoding='utf8')
