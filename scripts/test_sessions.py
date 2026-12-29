"""Small synthetic unit tests only. Never used in the dashboard or reported results."""
from pathlib import Path
import duckdb
q=Path(__file__).resolve().parents[1]/'sql'
db=duckdb.connect(config={'threads':2})
db.execute('create table events(event_date varchar,ts bigint,event_name varchar,uid varchar,sid varchar,device varchar,medium varchar,tx varchar,usd double)')
names=['session_start','view_item','add_to_cart','begin_checkout','purchase']
def add(u,seq,tx=None,rev=None,s='1',day='20201130'):
 for ts,i in seq:
  db.execute('insert into events values(?,?,?,?,?,?,?,?,?)',[day,ts,names[i],u,s,'mobile','organic',tx if i==4 else None,rev if i==4 else None])
full=list(enumerate(range(5)))
add('A',full+[(5,4)],'X',25)
add('B',[(1,0),(2,1),(3,4)],'Y',19)
add('C',[(0,0),(1,2),(2,1),(3,3),(4,4)],'Z',15)
add('D',[(0,0),(0,1),(1,2),(2,3),(3,4)],'(not set)',14)
add('A',[(1,0),(2,0),(3,1)],s='2')
add('E',[(1,0),(2,1)],s=None)
add('F',[(2,4)],'F',2)
add('G',full[:4]);add('G',[(8,4)],'G',33,day='20201201')
db.execute('create table journey as '+(q/'sessions.sql').read_text())
r=db.execute((q/'summary.sql').read_text()).fetchall()[0]
assert r==('202011','mobile','Organic',6,6,3,3,3,5,6,1,1,1,2,58.0),r
print('Fixture passed: composite keys, repeated starts, missing keys, unordered and tied events, missing checkout, duplicate IDs, masked IDs, no start, cross-month purchase')
