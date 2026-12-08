# GET /api/v1/logs/search

**Audit result · Passed**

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
| Text query combined with exact service and HTTP-status filters against live Elasticsearch | `200`, with the expected single matching document |
| Text filters, date bounds, pagination, defaults and no-match behavior | Passed in the backend search tests |
| Invalid page size, result window, Elasticsearch query and unavailable client | `422`, `400`, `400` and `503` as expected |
| Unexpected search response shape | `500` with `{"error":"Failed to search logs"}` |
| OpenAPI response documentation | Includes `200`, `400`, `422`, `500`, `502` and `503` |
| Automatic `HEAD` with a test Elasticsearch client | `200` with an empty body |

The live search used a temporary data stream matching `logs-ecom-*`; it was deleted after the test. The live cluster does not have the repository's `logs-ecom-template`, so a normal index write to that pattern is currently captured by Elasticsearch's built-in data-stream template. This is a deployment mismatch, not a search-handler failure.

[Route and schemas](../App/backend/src/routes/SearchLogRoutes.py) · [Query implementation](../App/backend/src/controllers/SearchLogController.py) · [Ingestion results](post-stream-file.md) · [Audit report](README.md)
