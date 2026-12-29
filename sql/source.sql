-- BigQuery Standard SQL. The original GA4 export stores session IDs in repeated records.
SELECT event_date, event_timestamp AS ts, event_name, user_pseudo_id AS uid,
       (SELECT CAST(ep.value.int_value AS STRING)
        FROM UNNEST(event_params) AS ep WHERE ep.key = 'ga_session_id' LIMIT 1) AS sid,
       device.category AS device, traffic_source.medium AS medium,
       ecommerce.transaction_id AS tx, ecommerce.purchase_revenue_in_usd AS usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
AND event_name IN ('session_start','view_item','add_to_cart','begin_checkout','purchase')
