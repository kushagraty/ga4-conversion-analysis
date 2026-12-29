-- GoogleSQL. Paste into BigQuery with a query project and US location.
CREATE TEMP TABLE events AS
-- BigQuery Standard SQL. The original GA4 export stores session IDs in repeated records.
SELECT event_date, event_timestamp AS ts, event_name, user_pseudo_id AS uid,
       (SELECT CAST(ep.value.int_value AS STRING)
        FROM UNNEST(event_params) AS ep WHERE ep.key = 'ga_session_id' LIMIT 1) AS sid,
       device.category AS device, traffic_source.medium AS medium,
       ecommerce.transaction_id AS tx, ecommerce.purchase_revenue_in_usd AS usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
AND event_name IN ('session_start','view_item','add_to_cart','begin_checkout','purchase');
CREATE TEMP TABLE journey AS
-- Session key is the pair (uid, sid). Start event defines cohort and first-user medium.
WITH valid AS (
 SELECT *, CASE WHEN tx IS NULL OR lower(trim(tx)) IN ('','(not set)','<other>','(data deleted)','(not provided)','undefined','null') THEN NULL ELSE trim(tx) END AS txid
 FROM events WHERE uid IS NOT NULL AND sid IS NOT NULL
), start_rows AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY uid,sid ORDER BY ts,event_date,device,medium) AS seq
 FROM valid WHERE event_name='session_start'
), starts AS (
 SELECT uid,sid,ts AS t0,substr(event_date,1,6) AS cohort,
 CASE WHEN device IN ('desktop','mobile','tablet') THEN device ELSE 'unknown' END AS device,
 CASE WHEN medium='organic' THEN 'Organic' WHEN medium='referral' THEN 'Referral'
 WHEN medium='(none)' THEN 'Direct' WHEN medium IN ('cpc','ppc') THEN 'Paid'
 ELSE 'Other / unknown' END AS channel FROM start_rows WHERE seq=1
), views AS (
 SELECT s.uid,s.sid,MIN(e.ts) AS t1 FROM starts s JOIN valid e USING(uid,sid)
 WHERE e.event_name='view_item' AND e.ts>=s.t0 GROUP BY s.uid,s.sid
), carts AS (
 SELECT v.uid,v.sid,MIN(e.ts) AS t2 FROM views v JOIN valid e USING(uid,sid)
 WHERE e.event_name='add_to_cart' AND e.ts>=v.t1 GROUP BY v.uid,v.sid
), checkouts AS (
 SELECT a.uid,a.sid,MIN(e.ts) AS t3 FROM carts a JOIN valid e USING(uid,sid)
 WHERE e.event_name='begin_checkout' AND e.ts>=a.t2 GROUP BY a.uid,a.sid
), purchases AS (
 SELECT c.uid,c.sid,MIN(e.ts) AS t4 FROM checkouts c JOIN valid e USING(uid,sid)
 WHERE e.event_name='purchase' AND e.ts>=c.t3 GROUP BY c.uid,c.sid
), checkout_seen AS (
 SELECT uid,sid,MIN(ts) AS first_checkout FROM valid WHERE event_name='begin_checkout' GROUP BY uid,sid
), orders AS (
 SELECT e.*, h.first_checkout,
 ROW_NUMBER() OVER(PARTITION BY e.txid ORDER BY e.ts,e.uid,e.sid,e.usd) AS tx_seq
 FROM valid e LEFT JOIN checkout_seen h USING(uid,sid) WHERE event_name='purchase'
), audit AS (
 SELECT o.uid,o.sid,COUNT(*) AS purchase_events,
 SUM(CASE WHEN txid IS NULL THEN 1 ELSE 0 END) AS missing_ids,
 SUM(CASE WHEN txid IS NOT NULL AND tx_seq>1 THEN 1 ELSE 0 END) AS repeated_ids,
 SUM(CASE WHEN first_checkout IS NULL OR first_checkout>ts THEN 1 ELSE 0 END) AS no_checkout,
 SUM(CASE WHEN txid IS NOT NULL AND tx_seq=1 AND usd IS NOT NULL AND ts>=p.t4 THEN 1 ELSE 0 END) AS priced_orders,
 SUM(CASE WHEN txid IS NOT NULL AND tx_seq=1 AND usd IS NOT NULL AND ts>=p.t4 THEN usd ELSE 0 END) AS priced_usd
 FROM orders o LEFT JOIN purchases p USING(uid,sid) GROUP BY o.uid,o.sid
)
SELECT s.uid,s.sid,s.cohort,s.device,s.channel,s.t0,v.t1,a.t2,c.t3,p.t4,
 COALESCE(q.purchase_events,0) AS purchase_events, COALESCE(q.missing_ids,0) AS missing_ids,
 COALESCE(q.repeated_ids,0) AS repeated_ids,COALESCE(q.no_checkout,0) AS no_checkout,
 COALESCE(q.priced_orders,0) AS priced_orders,COALESCE(q.priced_usd,0) AS priced_usd
FROM starts s LEFT JOIN views v USING(uid,sid) LEFT JOIN carts a USING(uid,sid)
LEFT JOIN checkouts c USING(uid,sid) LEFT JOIN purchases p USING(uid,sid) LEFT JOIN audit q USING(uid,sid);
SELECT cohort,device,channel,COUNT(*) AS sessions,COUNT(t1) AS viewed,COUNT(t2) AS carted,
COUNT(t3) AS checkouts,COUNT(t4) AS buyers,
SUM(CASE WHEN purchase_events>0 THEN 1 ELSE 0 END) AS any_purchase,
SUM(purchase_events) AS purchase_events,SUM(missing_ids) AS missing_ids,
SUM(repeated_ids) AS repeated_ids,SUM(no_checkout) AS no_checkout,
SUM(priced_orders) AS priced_orders,ROUND(SUM(priced_usd),2) AS priced_usd
FROM journey GROUP BY cohort,device,channel ORDER BY cohort,device,channel;
