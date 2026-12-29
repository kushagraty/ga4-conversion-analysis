SELECT cohort,device,channel,COUNT(*) AS sessions,COUNT(t1) AS viewed,COUNT(t2) AS carted,
COUNT(t3) AS checkouts,COUNT(t4) AS buyers,
SUM(CASE WHEN purchase_events>0 THEN 1 ELSE 0 END) AS any_purchase,
SUM(purchase_events) AS purchase_events,SUM(missing_ids) AS missing_ids,
SUM(repeated_ids) AS repeated_ids,SUM(no_checkout) AS no_checkout,
SUM(priced_orders) AS priced_orders,ROUND(SUM(priced_usd),2) AS priced_usd
FROM journey GROUP BY cohort,device,channel ORDER BY cohort,device,channel
