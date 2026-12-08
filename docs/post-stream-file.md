# POST /api/v1/files/{file_id}/stream

**Audit result · TCP delivery passed. Elasticsearch indexing failed.**

Reads a stored upload and sends one JSON event per line to Logstash over TCP. Supply the upload's `id` as `file_id`. The request takes no body. The application writes `processing` before sending and `completed` after the send and TCP write-side shutdown. Indexing happens separately.

## Request

~~~powershell
$fileId = "<id from the upload response>"
curl.exe -i -X POST "http://127.0.0.1:5000/api/v1/files/$fileId/stream"
~~~

JSON is streamed as individual objects. The CSV parser converts supported numeric, boolean, tag and nested JSON fields. For TXT, each nonblank line becomes a trimmed `message` with `level` set to `INFO`. Events include `source_file` and `source_format`.

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | The application finished sending over TCP | `message` and integer `streamed` |
| `400 Bad Request` | File contains invalid records or no records | `error` |
| `404 Not Found` | Invalid or absent metadata ID, or stored upload missing | `error` |
| `500 Internal Server Error` | Metadata lookup, configuration or another streaming operation fails | `error` |
| `502 Bad Gateway` | The Logstash connection or send fails | `{"error":"Could not send log records to Logstash"}` |

Example `200` response observed for a CSV fixture.

~~~json
{
  "message": "Log records were sent to Logstash; Elasticsearch indexing is asynchronous",
  "streamed": 2
}
~~~

## Verification

| Scenario | HTTP result | Observed follow-up |
| --- | --- | --- |
| JSON object, JSON array, JSON Lines, CSV and TXT | `200` for all five files. Record counts were 1, 2, 2, 2 and 2. | MongoDB persisted `completed`. Elasticsearch contained **0 of 9** test records. |
| JSON with explicit ISO 8601 `@timestamp` and CSV with ISO 8601 `timestamp` | `200` with `streamed: 1` each | MongoDB persisted `completed`. Elasticsearch contained **0 of 2** test records. |
| Empty array, header-only CSV, whitespace-only TXT, JSON scalar records or malformed typed CSV field | `400` | MongoDB persisted `failed`. |
| CSV with one all-empty data row and one populated row | `200` with `streamed: 2` | Upload metadata reported `NbLog: 1`. The streamer sent the all-empty row too. |
| Invalid or nonexistent ID | `404` | `File not found` |
| Metadata present and upload file missing | `404` | `Stored upload file not found`. The fixture stayed `waiting`. |
| Invalid `LOGSTASH_PORT` | `500` | `Logstash is not configured correctly`. The fixture stayed `waiting`. |
| Database unavailable in the application process | `500` | `Failed to retrieve file for streaming` |
| TCP connection refused | `502` | MongoDB persisted `failed`. |
| Automatic `OPTIONS` | `200` | `Allow` listed `POST` and `OPTIONS`. |

## Indexing failure

Logstash received the events and added `_dateparsefailure` in the TCP pipeline. This happened with both generated and explicit timestamps. The pipeline routed those events to `logs-dead-letter`, which Elasticsearch had resolved to a data stream using its built-in template. Elasticsearch rejected the pipeline's `index` operation with HTTP `400` and the reason `only write ops with an op_type of create are allowed in data streams`.

Search queries against `logs-ecom-*` found none of the eleven representative events. The search API also returned an empty result for the timestamped JSON and CSV fixtures. [Search verification](get-log-search.md#verification)

[Route](../App/backend/src/routes/file_routes.py#L66) · [Streaming controller](../App/backend/src/controllers/log_stream_controller.py) · [Logstash TCP pipeline](../k8s/logstash/pipeline/tcp.conf) · [Audit report](README.md)
