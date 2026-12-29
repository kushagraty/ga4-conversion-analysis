"""Offline analysis. All computation starts from the bundled five-event extract."""
from pathlib import Path
import duckdb, csv, json, hashlib, sqlglot
root=Path(__file__).resolve().parents[1]
q=root/'sql'; out=root/'outputs'; data=root/'data'
out.mkdir(exist_ok=True)
db=duckdb.connect(config={'threads':4,'memory_limit':'2300MB'})
def sql(s):return (q/(s+'.sql')).read_text(encoding='utf8').strip()
def run(s):return db.execute(s)
def rows(s):
 c=run(s); ks=[i[0] for i in c.description];return [dict(zip(ks,x)) for x in c.fetchall()]
def export(name,records):
 with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=records[0].keys(),lineterminator='\n');w.writeheader();w.writerows(records)
bq='-- GoogleSQL. Paste into BigQuery with a query project and US location.\nCREATE TEMP TABLE events AS\n'+sql('source')+';\nCREATE TEMP TABLE journey AS\n'+sql('sessions')+';\n'+sql('summary')+';\n'
(q/'BigQuery.sql').write_text(bq,encoding='utf8')
sqlglot.parse(bq,read='bigquery',error_level=sqlglot.ErrorLevel.RAISE)
db.execute("CREATE TEMP TABLE events AS SELECT * FROM read_parquet(?)",[str(data/'events.parquet')])
run('CREATE TEMP TABLE journey AS '+sql('sessions'))
run('CREATE TEMP TABLE funnel AS '+sql('summary'))
f=rows('select * from funnel order by 1,2,3')
export('funnel',f)
a=rows("""select count(*) as event_rows, count(distinct event_date) as days,
sum(case when uid is null or sid is null then 1 else 0 end) as missing_keys,
count(*) filter(event_name='session_start') as starts,count(*) filter(event_name='purchase') as raw_purchases,
count(*) filter(event_name='purchase' and j.uid is null) as purchase_without_start
from events e left join (select uid as k,sid as sk,uid from journey) j on e.uid=j.k and e.sid=j.sk""".replace('when uid','when e.uid'))[0]
a.update(rows("""select count(*) as sessions,count(t4) as buyers,sum(purchase_events) as purchase_events,
sum(repeated_ids) as repeated_ids,sum(missing_ids) as missing_ids,sum(no_checkout) as no_checkout,
sum(priced_orders) as priced_orders,sum(priced_usd) as priced_usd,count(*) filter(t4 is null and purchase_events>0) as outside_funnel,
count(*) filter(t4 is not null and (t1=t0 or t2=t1 or t3=t2 or t4=t3)) as buyers_with_ties from journey""")[0])
export('audit',[a])
print(a,flush=True)
for k in ('cohort','device','channel'):
 export(k,rows(f"""select {k},sum(sessions) as sessions,sum(viewed) as viewed,sum(carted) as carted,sum(checkouts) as checkouts,sum(buyers) as buyers, sum(any_purchase) as any_purchase,
  sum(buyers)/sum(sessions) as cvr,sum(buyers)/nullif(sum(checkouts),0) as completion from funnel group by 1 order by 1"""))
mix=rows("""with m as (select cohort,device,sum(sessions) as n,sum(buyers)/sum(sessions) as r from funnel group by 1,2),
w as (select *,n/sum(n) over(partition by cohort) as wt from m)
select w.cohort, sum(w.r*w.wt) as observed,sum(w.r*b.wt) as at_nov_mix,
sum((w.r-b.r)*b.wt) as within_effect,sum(w.r*(w.wt-b.wt)) as mix_effect,
sum(w.r*w.wt-b.r*b.wt) as total_change from w join w b using(device) where b.cohort='202011' group by 1 order by 1""")
export('mix',mix)
sc=rows("""with totals as (select sum(checkouts) as n,sum(buyers) as b,sum(priced_usd)/sum(priced_orders) as aov from funnel)
select pp, aov, least(n-b,n*pp/100.0) as extra_orders,least(n-b,n*pp/100.0)*aov as extra_usd from totals cross join (values (0.5),(1.0),(2.0),(5.0)) d(pp) order by 1""")
export('scenarios',sc)
def check(test,description):
 if not test:raise ValueError(description)
 checks.append('PASS  '+description)
checks=[]
check(len(sqlglot.parse(bq,read='bigquery'))==3,'BigQuery script parsed as three statements; no cloud execution')
inventory={r['event_name']:int(r['n']) for r in csv.DictReader(open(data/'inventory.csv'))}
check(a['days']==92 and sum(inventory.values())==4295584,'92 dates and 4,295,584 events in the full inventory')
check(all(inventory[k]==n for k,n in run('select event_name,count(*) from events group by 1').fetchall()),'Source event counts reconcile')
check(run('select count(*) from (select uid,sid from journey group by 1,2 having count(*)>1)').fetchone()[0]==0,'Unique composite session key')
check(run('select count(*) from journey where t1<t0 or t2<t1 or t3<t2 or t4<t3').fetchone()[0]==0,'Non-decreasing stage times')
check(all(z['sessions']>=z['viewed']>=z['carted']>=z['checkouts']>=z['buyers']>=0 for z in f),'Monotone closed funnel in every segment')
check(a['raw_purchases']==a['purchase_events']+a['purchase_without_start'],'Purchase scope reconciliation')
check(a['sessions']==sum(z['sessions'] for z in f) and a['buyers']==sum(z['buyers'] for z in f),'Funnel totals reconcile')
check(a['priced_orders']>0 and a['priced_orders']<=a['purchase_events']-a['repeated_ids']-a['missing_ids'],'Priced order count within ID coverage')
check(len(mix)==3 and all(abs(r['within_effect']+r['mix_effect']-r['total_change'])<1e-10 and abs(r['observed']-mix[0]['observed']-r['total_change'])<1e-10 for r in mix),'Fixed mix effects reconcile to observed changes')
check(len(set((z['cohort'],z['device'],z['channel']) for z in f))==len(f),'One row per month, device and acquisition group')
check(all(0<=r['extra_orders']<=sum(z['checkouts']-z['buyers'] for z in f) for r in sc),'Scenario respects checkout ceiling')
(out/'checks.txt').write_text('\n'.join(checks)+'\nParquet SHA256 '+hashlib.sha256((data/'events.parquet').read_bytes()).hexdigest()+'\n')
print(len(checks),'checks passed')
