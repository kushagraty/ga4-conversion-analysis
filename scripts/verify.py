"""Independent replay from events, without DuckDB or SQL, for the five stage counts."""
import pyarrow.parquet as pq, csv,collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]
steps=['session_start','view_item','add_to_cart','begin_checkout','purchase']
counts=[0]*5
by_month=collections.defaultdict(lambda:[0]*5)
prev=None; n=0
def process(events):
 if not events:return
 reached=0
 for t,k,d in sorted(events):
  if k==reached:
   if k==0:month=d[:6]
   counts[k]+=1;by_month[month][k]+=1; reached+=1
for batch in pq.ParquetFile(root/'data/events.parquet').iter_batches(columns=['uid','sid','ts','event_name','event_date']):
 for u,s,t,e,d in zip(*batch.to_pydict().values()):
  if u is None or s is None:continue
  if (u,s)!=prev:
   if prev is not None:process(block)
   prev=(u,s);block=[]
  block.append((t,steps.index(e),d))
process(block)
for row in csv.DictReader(open(root/'outputs/cohort.csv')):
 assert by_month[row['cohort']]==[int(row[x]) for x in ['sessions','viewed','carted','checkouts','buyers']],(by_month,row)
print('Independent event replay agrees',counts)
