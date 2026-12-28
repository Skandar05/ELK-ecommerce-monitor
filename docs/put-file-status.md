# PUT /api/v1/files/{file_id}

**Audit result · Passed**

`PUT` is an alias for the status-only update operation. Valid values are `waiting`, `processing`, `completed` and `failed`.

## Request

~~~http
PUT /api/v1/files/{file_id} HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/json

{"status":"processing"}
~~~

The expected input is a JSON object with a single `status` field. The status values in the model are `waiting`, `processing`, `completed` and `failed`.

## Responses

| HTTP status | Condition | Response |
| --- | --- | --- |
| `200 OK` | Status updated | `message` and updated `file` metadata |
| `400 Bad Request` | Unsupported or invalid update | `error` |
| `404 Not Found` | Malformed or missing file ID | `error` |
| `422 Unprocessable Content` | Missing/invalid JSON body | APIFlask validation details |
| `500 Internal Server Error` | Metadata update fails | `error` |

## Verification

The full backend suite passed the valid transition, invalid status, missing body, extra field, nonexistent ID and database-error cases. The operation is present in OpenAPI.

[Route](../App/backend/src/routes/file_routes.py) · [Status model](../App/backend/src/models/Files.py) · [Status tests](../App/backend/src/tests/test_file_api.py) · [PATCH status](patch-file-status.md) · [Audit report](README.md)
