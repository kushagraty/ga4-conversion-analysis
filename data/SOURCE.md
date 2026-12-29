# Snapshot provenance

Google Analytics [obfuscated GA4 e-commerce sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset), 1 November 2020 through 31 January 2021, inclusive. The original nested source is bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*.

Local input comes from the [flattened mirror by gizdevans](https://huggingface.co/datasets/gizdevans/ga4-bq-flattened-data/tree/29f8ceef9152ff23b9c5446f40c1fb7c059f34d5). The mirror declares MIT licensing. Google provided obfuscated sample records, so identifiers and behavioural patterns may be distorted. No live store or customer account was accessed.

[Full CSV at the pinned revision](https://huggingface.co/datasets/gizdevans/ga4-bq-flattened-data/resolve/29f8ceef9152ff23b9c5446f40c1fb7c059f34d5/full_flatten_data.csv) is optional. Its SHA-256 is f09b13d6d59f8fd72ef07095eb95085388fa873129961eb116fc0d20dc1e9012. To rebuild from this source, run python scripts/prepare.py /path/to/full_flatten_data.csv followed by python scripts/rebuild.py. Allow several GB for temporary files.

The preparation script verifies the hash, removes 31 exact repeated header lines, inventories 4,295,584 event records and stores only 844,030 records across five event names. The bundled Parquet is sorted by pseudonymous user, session and microsecond timestamp for the independent replay. The inventory covers all event types. No synthetic rows are used in production. Small artificial edge cases exist only in scripts/test_sessions.py.

| Local field | Mirror field | Original Google field |
|---|---|---|
| event_date | event_date | event_date (YYYYMMDD) |
| ts | event_timestamp | event_timestamp |
| event_name | event_name | event_name |
| uid | user_pseudo_id | user_pseudo_id |
| sid | ga_session_id | ga_session_id from event_params |
| device | device_category | device.category |
| medium | traffic_medium | traffic_source.medium |
| tx | ecom_transaction_id | ecommerce.transaction_id |
| usd | ecom_revenue_usd | ecommerce.purchase_revenue_in_usd |

## MIT license for the flattened dataset

Attribution to Dmitrijs Gizdevans (gizdevans), GA4 BigQuery Flattened Dataset. Original data from Google Analytics.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
