# PUT /api/v1/files/{file_id}

**Audit result · Unavailable in the tested checkout**

The repository test suite treats `PUT` as an alias for a status-only update. The current Flask route table has no `PUT` registration for this URL.

## Expected request from the repository tests

~~~http
PUT /api/v1/files/{file_id} HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/json

{"status":"processing"}
~~~

The expected input is a JSON object with a single `status` field. The status values in the model are `waiting`, `processing`, `completed` and `failed`.

## Observed response

~~~http
HTTP/1.1 405 Method Not Allowed
Content-Type: application/json

{"detail":{},"message":"Method Not Allowed"}
~~~

| Scenario | Expected by the existing contract | Observed |
| --- | --- | --- |
| Existing ID and valid status | `200` with updated metadata | `405`. The record stayed `waiting`. |
| Unknown status | `400` | `405` |
| Missing status | `422` | `405` |
| Nonexistent ID with a valid status | `404` | `405` |

`OPTIONS /api/v1/files/{file_id}` returned `GET`, `HEAD`, `DELETE` and `OPTIONS` in `Allow`. The generated OpenAPI document omits this operation.

[Current routes](../App/backend/src/routes/file_routes.py) · [Status tests](../App/backend/src/tests/test_file_api.py#L128) · [PATCH status](patch-file-status.md) · [Audit report](README.md)
