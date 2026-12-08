# POST /api/v1/files/{file_id}/stream

**Audit result · Passed through Elasticsearch**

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
| JSON object, array, JSON Lines, CSV and TXT unit cases | `200` with expected record counts | The mocked Logstash socket received one JSON line per record. |
| Generated CSV and NDJSON sent through the API and isolated TCP pipeline | `200`, `streamed: 34` for each | Elasticsearch indexed 34 records from each file; no parse failures. |
| Generated files read directly by the repository CSV and JSON pipelines | N/A (file inputs) | Elasticsearch indexed 34 records from each file; no parse failures. |
| Empty array, header-only CSV, whitespace-only TXT, scalar JSON records or invalid typed fields | `400` at upload | Invalid input is rejected before streaming. |
| CSV with a blank row and one populated row | `200` with `streamed: 1` | Upload metadata also reports `NbLog: 1`. |
| Invalid or nonexistent ID | `404` | `File not found` |
| Metadata present and upload file missing | `404` | `Stored upload file not found`. The fixture stayed `waiting`. |
| Invalid `LOGSTASH_PORT` | `500` | `Logstash is not configured correctly`. The fixture stayed `waiting`. |
| Database unavailable in the application process | `500` | `Failed to retrieve file for streaming` |
| TCP connection refused | `502` | MongoDB persisted `failed`. |
| Automatic `OPTIONS` | `200` | `Allow` listed `POST` and `OPTIONS`. |

The JSON codecs parse `@timestamp` when decoding JSON. Applying the Logstash `date` filter to that already-parsed value caused `_dateparsefailure`; the redundant filter is removed from the JSON and TCP pipelines. The CSV pipeline continues to parse its plain `timestamp` column. Dead-letter output now uses `ecom-dead-letter-*`, outside Elasticsearch's built-in `logs-*-*` data-stream naming pattern.

The existing Kubernetes Logstash pod still runs its older `logstash.conf` configuration, not the checked-in four-pipeline setup. The end-to-end verification therefore used an isolated Logstash process with the current filters and temporary index names; the cluster was not changed. See the [deployment caveat](README.md#deployment-caveat).

[Route](../App/backend/src/routes/file_routes.py#L66) · [Streaming controller](../App/backend/src/controllers/log_stream_controller.py) · [Logstash TCP pipeline](../k8s/logstash/pipeline/tcp.conf) · [Audit report](README.md)
