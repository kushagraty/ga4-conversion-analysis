"""Optional full-source rebuild: python scripts/prepare.py /path/to/full_flatten_data.csv"""
from pathlib import Path
import sys,hashlib,duckdb,csv
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve()
h=hashlib.sha256()
with src.open('rb') as f:
 for piece in iter(lambda:f.read(2**20),b''):h.update(piece)
if h.hexdigest()!='f09b13d6d59f8fd72ef07095eb95085388fa873129961eb116fc0d20dc1e9012':raise ValueError('Source hash differs from published LFS object')
# The publisher concatenated CSV shards. Strip only exact repeated header lines.
import tempfile
temp=tempfile.TemporaryDirectory()
clean=Path(temp.name)/'clean.csv'
with src.open('rb') as inp, clean.open('wb') as dst:
 header=inp.readline()
 dst.write(header)
 skipped=0
 for line in inp:
  if line==header: skipped+=1
  else: dst.write(line)
print('Embedded headers skipped:',skipped,flush=True)
src=clean
db=duckdb.connect(config={'threads':4,'memory_limit':'1800MB'})
cols=next(csv.reader(open(src,encoding='utf-8-sig')))
fields=','.join("'"+k+"':'VARCHAR'" for k in cols)
db.execute("""CREATE TEMP TABLE src AS SELECT event_date, event_timestamp::bigint AS ts,event_name,user_pseudo_id,ga_session_id,
 device_category,traffic_medium,ecom_transaction_id,ecom_revenue_usd::double AS usd FROM read_csv(?,auto_detect=false,header=true,delim=',',quote='"',escape='"',columns={"""+fields+"})",[str(src)])
print(db.execute('select count(*),min(event_date),max(event_date),count(distinct event_date) from src').fetchall(),flush=True)
assert db.execute('select count(*) from src').fetchone()[0]==4295584
dest=root/'data'
db.execute("COPY (select event_name,count(*) as n from src group by 1 order by 1) TO ? (HEADER, FORMAT CSV)",[str(dest/'inventory.csv')])
db.execute("""COPY (SELECT event_date,ts,event_name,user_pseudo_id AS uid,ga_session_id AS sid,device_category AS device,traffic_medium AS medium,ecom_transaction_id AS tx,usd
FROM src WHERE event_name in ('session_start','view_item','add_to_cart','begin_checkout','purchase')
ORDER BY uid,sid,ts,event_name,device,medium,tx,usd,event_date) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",[str(dest/'events.parquet')])
