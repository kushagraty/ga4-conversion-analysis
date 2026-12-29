"""Compare exported BigQuery results with the bundled session summary."""
from pathlib import Path
import sys,csv,decimal
def read(p):
 with open(p,encoding='utf-8-sig') as f:
  r=csv.DictReader(f)
  out={}
  for row in r:
   key=tuple(row.pop(k) for k in ['cohort','device','channel'])
   if key in out:raise ValueError(('Repeated group',key))
   out[key]={k:decimal.Decimal(v) for k,v in row.items()}
  return out
expected=read(Path(__file__).resolve().parents[1]/'outputs/funnel.csv')
actual=read(sys.argv[1])
for k in sorted(set(expected)|set(actual)):
 if expected.get(k)!=actual.get(k):
  print(k,'local',expected.get(k),'export',actual.get(k))
if expected!=actual:sys.exit('Differences found. Review snapshot, field mappings and types.')
print('Exact match across',len(expected),'groups.')
