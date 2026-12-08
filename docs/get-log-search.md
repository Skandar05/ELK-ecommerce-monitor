# GET /api/v1/logs/search

**Audit result · Queries passed against indexed records. Streamed fixtures had no searchable records.**

Searches the Elasticsearch index pattern `logs-ecom-*`. Results are ordered by relevance, then by `@timestamp` descending. All query parameters are optional. An unfiltered request matches all records in the index pattern.

## Request

~~~powershell
curl.exe -i --get "http://127.0.0.1:5000/api/v1/logs/search" `
  --data-urlencode "q=timeout" `
  --data-urlencode "service=audit-payment" `
  --data-urlencode "from=2026-12-08T00:00:00Z" `
  --data-urlencode "page=1" `
  --data-urlencode "size=10"
~~~

## Query parameters

| Parameters | Type | Behavior |
| --- | --- | --- |
| `q` | String | Full-text search across `message`, `product_name` and `user_agent`. Matches in `message` receive extra weight. |
| `message` | String | Phrase match on the log message |
| `service`, `level`, `event_type`, `environment`, `country`, `status`, `source_format` | String | Exact Elasticsearch term filters |
| `user_id`, `session_id`, `product_id`, `order_id`, `payment_id` | String | Exact identifier filters |
| `payment_method`, `currency`, `http_method`, `ip_address` | String | Exact term filters |
| `http_status` | Integer | Exact numeric status filter |
| `is_bot`, `is_suspicious` | Boolean | Exact boolean filters. Use `true` or `false`. |
| `from`, `to` | String | Inclusive lower and upper bounds on `@timestamp`. Use timestamps with explicit offsets, such as `2026-12-08T00:00:00Z`. |
| `page` | Integer | 1-based page, default `1` |
| `size` | Integer | 1–100 results per page, default `25` |

Provided filters are combined with AND. The requested page must end within Elasticsearch's first 10,000 results, so `page × size` must be at most `10000`.

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | Search completed | `total`, `page`, `size`, `pages` and `results`. Each hit has `id`, `index` and `source`, the Elasticsearch document body. |
| `400 Bad Request` | A filter is rejected by Elasticsearch, or pagination exceeds 10,000 results | `error` |
| `422 Unprocessable Content` | A query parameter fails schema validation | `message` and field errors under `detail.query` |
| `500 Internal Server Error` | An unexpected search error reaches the fallback handler | `{"error":"Failed to search logs"}` |
| `502 Bad Gateway` | Elasticsearch rejects the request with an upstream error or its connection fails | `error` |
| `503 Service Unavailable` | The application has no Elasticsearch client | `{"error":"Elasticsearch is not available"}` |

Example `200` response with zero matches.

~~~json
{
  "total": 0,
  "page": 1,
  "size": 25,
  "pages": 0,
  "results": []
}
~~~

## Verification

| Scenario | Observed |
| --- | --- |
| Default search with data indexed directly in Elasticsearch | `200` with page `1`, size `25` and all five seeded records, including the deletion test record |
| Text in message, product name or user agent | `200` and the expected document IDs |
| Combined exact filters, including boolean and integer fields | `200` and the two matching IDs in descending timestamp order |
| Phrase and equal `from` / `to` bounds | `200`. An event exactly on both bounds was included. |
| Three matches with size 2 | Two IDs on page 1, one on page 2 and zero on page 3. All pages reported `total: 3` and `pages: 2`. |
| No matches, unused index pattern or reversed date bounds | `200` with an empty result array |
| Unknown query parameter | Ignored in the tested request |
| Invalid page, size, integer or boolean | `422` with field-level details |
| Malformed timestamp or IP address against mapped indices | `400` |
| `page=100&size=100`, then `page=101&size=100` | `200` within the window, then `400` above it |
| Missing client, refused connection, malformed upstream response | `503`, `502` and `500` respectively |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `HEAD` had an empty body. |
| Search for the two timestamped records sent through Logstash | `200` with `total: 0`. The records failed to index. |

The OpenAPI operation lists `200`, `400`, `422`, `502` and `503`. The injected unexpected-response case exercised the additional `500` fallback.

[Route and schemas](../App/backend/src/routes/SearchLogRoutes.py) · [Query implementation](../App/backend/src/controllers/SearchLogController.py) · [Ingestion results](post-stream-file.md) · [Audit report](README.md)
