# ELK Project API test report

**Run date** 8 December 2026 (Africa/Tunis)

**Source reviewed** `feat/backend` at `a3de1bf` with the saved working-tree changes, including the log search route.

The audit covered all seven application operations registered by `App/backend/app.py`, three APIFlask documentation routes and two status-update methods still expected by the repository tests. Requests went over HTTP to a local Flask process using disposable MongoDB, Redis, Logstash and Elasticsearch services.

## Results by endpoint

| Operation | Result | Evidence |
| --- | --- | --- |
| [GET /api/health](get-health.md) | Passed | `200` with all three services healthy. A missing client produced `500` for each service. |
| [POST /api/v1/files/](post-files.md) | Passed for valid files. Validation gaps found. | JSON, CSV and TXT returned `201`, including a 100 MiB TXT file. One malformed CSV returned `500`. |
| [GET /api/v1/files/](get-files.md) | Passed | `200` for empty and populated collections. Returned newest metadata first. |
| [GET /api/v1/files/{file_id}](get-file.md) | Passed | `200` for existing metadata and `404` for malformed, missing or deleted IDs. |
| [DELETE /api/v1/files/{file_id}](delete-file.md) | Passed | `200` removed the file and MongoDB record. A repeated request returned `404`. |
| [POST /api/v1/files/{file_id}/stream](post-stream-file.md) | TCP passed. Indexing failed. | `200` and `completed` for seven representative files. Elasticsearch contained zero of the eleven events. |
| [GET /api/v1/logs/search](get-log-search.md) | Passed with indexed data | `200` with correct text matches, filters and pages for seeded data. Streamed fixtures were absent from search because ingestion failed. |
| [PATCH /api/v1/files/{file_id}](patch-file-status.md) | Unavailable | `405` for all tested payloads. The route was absent from the app and OpenAPI. |
| [PUT /api/v1/files/{file_id}](put-file-status.md) | Unavailable | `405` for all tested payloads. The route was absent from the app and OpenAPI. |
| [GET /openapi.json](get-openapi.md) | Passed | `200` and a parseable OpenAPI 3.1.0 document with seven registered operations. |
| [GET /docs](get-swagger-ui.md) | Passed for HTML delivery | `200` with the Swagger UI initializer. |
| [GET /docs/oauth2-redirect](get-swagger-oauth-redirect.md) | Passed for HTML delivery | `200` with the Swagger UI OAuth callback script. |

## Findings

- **Files were marked completed after TCP delivery and their events failed to index.** Logstash tagged all eleven representative records `_dateparsefailure`, including the two sent with valid ISO 8601 timestamps. It routed them to `logs-dead-letter`. Elasticsearch resolved that target as a data stream and rejected `index` writes with `400` because data streams require `create`. The timestamps, event IDs and Elasticsearch rejection appeared in Logstash's output. Queries found zero matching records. [Stream evidence](post-stream-file.md#indexing-failure)
- **Manual file status updates are unavailable.** Both `PATCH` and `PUT` returned `405` and left the test record at `waiting`. Four types of request were tested for each method, covering valid, invalid and missing status values plus a nonexistent ID. [PATCH result](patch-file-status.md) · [PUT result](put-file-status.md)
- **One malformed CSV returns a server error.** The test expected `400` for a CSV headed `a,b` with data row `,,extra`. The upload returned `500`. The record-counting code can call `strip()` on the list of excess cells returned by `csv.DictReader`. The temporary upload was removed. [Upload evidence](post-files.md#verification) · [Counting code](../App/backend/src/services/FileService.py#L74)
- **Upload and streaming validate different records.** Upload accepted empty fixtures, scalar records in JSON arrays and JSON Lines, and CSV data with a nonnumeric `http_status`. Streaming returned `400` for these inputs. A CSV with one empty data row and one populated row reported `NbLog: 1` at upload and `streamed: 2` when sent. [Upload evidence](post-files.md#verification) · [Stream evidence](post-stream-file.md#verification)
- **Search can return an undocumented `500`.** An injected malformed Elasticsearch response produced `{"error":"Failed to search logs"}`. The generated search operation lists `200`, `400`, `422`, `502` and `503`. [Search response evidence](get-log-search.md#responses)

## Existing test suite

**21 test methods ran.** Sixteen passed, including all six search tests. Five file API test methods failed, with eight failing assertions reported including subtests.

| Affected test method | Observed |
| --- | --- |
| `test_rest_upload_list_get_update_delete_flow` | The first `PATCH` returned `405` where the test expected `200`. Independent HTTP requests confirmed that deletion succeeds and `PUT` returns `405`. |
| `test_missing_and_invalid_ids_return_not_found` | The two `PATCH` cases expected to return `404` both returned `405`. |
| `test_update_only_allows_valid_status_values` | Three `PATCH` payloads returned `405` before the validation expected by the test. |
| `test_openapi_documents_upload_and_file_routes` | The assertion expected the unavailable `PATCH` and `PUT` methods in the spec. |
| `test_database_errors_return_json_server_errors_and_cleanup_upload` | Four errors were logged. The test expected a fifth from the unavailable status-update route. |

~~~powershell
Set-Location App/backend
$env:PYTHON_DOTENV_DISABLED = "1"
.\venv\Scripts\python.exe -B -m unittest discover -s src/tests -v
~~~

[File and health tests](../App/backend/src/tests/test_file_api.py) · [Search tests](../App/backend/src/tests/test_search_log_api.py)

## Test scope and environment

- Direct HTTP tests exercised Flask with Python `3.11.9` and APIFlask `3.1.3`. The project virtual environment uses APIFlask `3.1.3` and MongoEngine `0.29.3`. The repository pins are `0.10.2` and `1.2.0` respectively. The audit used the existing environment. [Requirements](../App/backend/requirements.txt)
- Dependencies were MongoDB `7.0.48`, Redis `7.4.12`, Logstash `8.17.0` and Elasticsearch `8.17.0`. Tests used temporary uploads, the repository TCP pipeline and the repository Elasticsearch index template. Search success was verified using directly indexed fixtures. Dependency faults were exercised by clearing clients in the test process or by making connections to a local closed port. [TCP pipeline](../k8s/logstash/pipeline/tcp.conf) · [Index template](../k8s/elasticsearch/index-template.json)
- Additional route checks verified Flask's automatic `HEAD` and `OPTIONS` responses. Both collection methods returned `308` without the trailing slash. The built-in `/static/…` handler returned `404` for a missing asset. Legacy `POST /api/v1/files/Add` returned `405`, and the old `GetAll`, `get/{file_id}` and `delete/{file_id}` URLs returned `404`.
- The audit targeted the local backend directly. The ingress manifest routes `/api` to the backend, sends `/docs` and `/openapi.json` through the frontend's `/` rule and configures a `10m` request-body cap. Kubernetes ingress behavior, browser rendering of Swagger assets and OAuth token exchange were outside the HTTP run. [Ingress manifest](../k8s/ingress/ingress.yaml)
