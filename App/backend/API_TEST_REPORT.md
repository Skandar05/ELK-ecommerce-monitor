# Backend Upload API Test Report

**Final run:** 2026-12-01 16:40:53 +01:00  
**Interpreter:** `App/backend/venv/Scripts/python.exe`  
**Result:** 11 tests passed, 0 failed

## What passed

| Test | Result | Coverage |
|---|---|---|
| `test_rest_upload_list_get_update_delete_flow` | PASS | Multipart upload, derived metadata, `waiting` default, status updates, stored-file cleanup on delete |
| `test_legacy_routes_remain_available_for_upload_and_crud` | PASS | Legacy `/Add`, `/GetAll`, `/get/<id>`, and `/delete/<id>` routes |
| `test_json_csv_and_txt_record_counts` | PASS | JSON object arrays and JSON Lines; CSV rows excluding header; nonblank TXT lines |
| `test_invalid_uploads_and_size_limit` | PASS | Unsupported extension, invalid JSON/text encoding, and 100 MB size enforcement |
| `test_missing_upload_is_documented_validation_error` | PASS | Missing multipart file returns 422 |
| `test_missing_and_invalid_ids_return_not_found` | PASS | Invalid and absent IDs return 404 |
| `test_update_only_allows_valid_status_values` | PASS | Status-only updates reject missing, invalid, or unrelated fields |
| `test_openapi_documents_upload_and_file_routes` | PASS | `/openapi.json`, multipart binary file schema, CRUD operations, health route, and `/docs` |
| `test_health_route_reports_dependencies` | PASS | Healthy dependency checks return 200 |
| `test_health_route_reports_dependency_failure` | PASS | Missing dependency returns an unhealthy response |
| `test_database_errors_return_json_server_errors_and_cleanup_upload` | PASS | Simulated database failures return JSON 500; failed upload is removed from disk |

Expected client/server error responses exercised above are passing assertions, not test failures.

## Test commands

```powershell
cd App/backend
.\venv\Scripts\python.exe -m unittest discover -s src/tests -v
.\venv\Scripts\python.exe -m compileall -q app.py src
```

Both passed. API test source: [`src/tests/test_file_api.py`](./src/tests/test_file_api.py).
Whitespace validation with `git diff --check` also passed. Swagger UI (`/docs`)
and the OpenAPI JSON (`/openapi.json`) both returned 200; all seven API paths,
including the legacy aliases, are documented. The upload operation is
`multipart/form-data` with a binary `file` field.

## Failed validation attempts and fixes

- **Earlier environment preflight:** system Python, outside the project venv, could not import `mongoengine`. The project venv was used for subsequent checks; the new file implementation uses native PyMongo and does not depend on MongoEngine.
- **Initial upload/OpenAPI test run (2026-12-01 16:36):** failed during response serialization because ISO date strings were passed to a Marshmallow `DateTime` field, and APIFlask response schema classes were supplied in the wrong form to custom response documentation. Health error output was also being filtered by its success schema. These were fixed by documenting the APIFlask-compatible response types, returning error `Response` objects unchanged through output validation, and describing serialized timestamps as ISO date-time strings.
- **Next OpenAPI assertion:** the test expected an inline request schema, while APIFlask correctly emitted a component `$ref`. The test now resolves and validates that referenced multipart schema.
- **Final run:** all 11 tests pass.

## Not covered by this run

Tests use Flask's test client and an in-memory collection implementing the PyMongo calls used by the repository. No live MongoDB, Logstash, Elasticsearch, or Redis connection was made. Logstash/Elasticsearch ingestion and status transitions are not wired up yet; uploads remain at `waiting` until another component updates the status.

Default upload storage is `App/backend/uploads` (overridable with `UPLOAD_FOLDER`). Uploaded size is recorded in bytes. JSON arrays count their elements, a JSON object counts as one log, JSON Lines count nonblank JSON records, CSV excludes its header, and TXT counts nonblank lines.
