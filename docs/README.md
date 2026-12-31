# ELK Project API and ingestion report

**Run date:** 8 December 2026
**Source:** repository `HEAD` `6b863fd`, plus the changes in this audit
**Overall result:** 22 backend tests pass; generated records pass the upload, stream and Logstash-to-Elasticsearch checks.

## Results by endpoint

| Operation | Result | Verification |
| --- | --- | --- |
| [GET /api/health](get-health.md) | Passed | Healthy and unavailable dependency cases return their documented statuses. |
| [POST /api/v1/files/](post-files.md) | Passed | Valid JSON, CSV and TXT; malformed/empty files and typed fields are rejected. Generated CSV and NDJSON uploads each report 34 logs. |
| [GET /api/v1/files/](get-files.md) | Passed | Empty and populated collections; newest-first metadata ordering. |
| [GET /api/v1/files/{file_id}](get-file.md) | Passed | Existing metadata, invalid/missing IDs and status updates. |
| [PATCH /api/v1/files/{file_id}](patch-file-status.md) | Passed | Valid status updates and invalid/missing IDs. |
| [PUT /api/v1/files/{file_id}](put-file-status.md) | Passed | Status-only update alias, including validation failures. |
| [DELETE /api/v1/files/{file_id}](delete-file.md) | Passed | Removes metadata and stored upload; repeated delete returns `404`. |
| [POST /api/v1/files/{file_id}/stream](post-stream-file.md) | Passed | Both generated files sent 34 records each; all 68 indexed through isolated Logstash pipelines with no parse failures. |
| [GET /api/v1/logs/search](get-log-search.md) | Passed | Unit cases and a real Elasticsearch-backed text/filter query. |
| [GET /openapi.json](get-openapi.md) | Passed | OpenAPI 3.1.0, five application paths and nine HTTP operations, including status updates. |
| [GET /docs](get-swagger-ui.md) | Passed | `200` and Swagger UI HTML. |
| [GET /docs/oauth2-redirect](get-swagger-oauth-redirect.md) | Passed | `200` and Swagger OAuth callback HTML. |

## Fixes made

- Restored `PATCH` and `PUT` file-status routes, controllers and OpenAPI documentation.
- Reused one parser for upload counting and streaming. It now rejects malformed CSV rows, non-object JSON records, invalid typed values/timestamps and files with no log records. Blank CSV rows are skipped consistently.
- Removed the redundant `date` filter from the JSON-codec Logstash pipelines. The JSON codec already parses `@timestamp`; re-parsing that value caused `_dateparsefailure`.
- Renamed the Logstash dead-letter target from `logs-dead-letter` to `ecom-dead-letter-*`, avoiding Elasticsearch's built-in `logs-*-*` data-stream template.
- Documented the search endpoint's unexpected-error `500` response in OpenAPI.

## Verification details

### Backend tests

All **22 tests passed** using the project Python 3.11 virtual environment:

~~~powershell
Set-Location App/backend
$env:PYTHON_DOTENV_DISABLED = "1"
.\venv\Scripts\python.exe -B -m unittest discover -s src/tests -v
~~~

Coverage includes health, upload, list/detail, PATCH/PUT, delete, stream behavior, OpenAPI, search filters/pagination, invalid inputs, error handling and cleanup. All eight modified Python files passed Pylance syntax checks.

### Generated-data integration

`script/generate_logs.py` produced 34 deterministic events in CSV and NDJSON using the project venv. Faker was installed into that venv after the generator reported it missing; no dependency manifest was changed. The generated files were uploaded through the API test client and streamed through Logstash 8.17.0 to Elasticsearch 8.17.0. A separate run exercised the repository CSV and JSON file pipelines. Each run indexed **34 CSV + 34 JSON events**, with **zero `_dateparsefailure` or `_jsonparsefailure` tags**. Temporary test indices were removed.

The search API was also called against live Elasticsearch with a temporary matching data stream, returned the expected single filtered result, and the temporary data stream was deleted. `GET /openapi.json`, `/docs` and `/docs/oauth2-redirect` each returned `200`.

### Dashboard data repair (9 December 2026)

The live cluster's Logstash deployment had drifted from the checked-in manifests, so it was updated with `kubectl apply -k k8s\logstash`. The index template pattern is now `logs-ecom-20*`: the broader `logs-ecom-*` also matched Elasticsearch's built-in audit data stream and Elasticsearch rejected the template. The single-replica deployment uses the `Recreate` strategy because both pods share the persistent Logstash data directory; JVM heap is capped at 512 MB and pipeline workers at 2 to fit the 1 GiB container limit.

The Logstash pod is ready with the `csv`, `json`, `tcp` and `txt` pipelines running. The backend stream route successfully sent the current-day generated file (2,161 records) and the two previously waiting uploads (5,400 records each). Elasticsearch now has structured documents and, at the time of this check, the live stats API returned nonzero totals: `today` 1,060, `7d` 1,060 and `30d` 6,460. Existing Elasticsearch data was not deleted.

### Deployment caveat at audit time

The following caveat records the cluster state during the 8 December audit, before the repair above. At that time, the running Kubernetes Logstash deployment was **not using the checked-in pipeline configuration**: its ConfigMap contained only `logstash.conf`, and its pod logs showed that file as the sole `main` pipeline. The live Elasticsearch cluster also did not contain `logs-ecom-template`; a normal `index` write to a fresh `logs-ecom-*` name was therefore captured by Elasticsearch's built-in data-stream template and rejected. No Kubernetes resources were applied during that audit. The successful ingestion integration used an isolated Logstash instance and temporary index names to avoid changing the live deployment or existing data.

The standard API tests use an in-memory MongoDB repository fixture and mocked Logstash socket; they do not prove live MongoDB/Redis health. Health route behavior was tested with healthy and unavailable dependency clients. The live cluster was left unchanged during the 8 December audit.

[File/health tests](../App/backend/src/tests/test_file_api.py) · [Search tests](../App/backend/src/tests/test_search_log_api.py) · [Logstash TCP pipeline](../k8s/logstash/pipeline/tcp.conf) · [Index template](../k8s/elasticsearch/index-template.template)
