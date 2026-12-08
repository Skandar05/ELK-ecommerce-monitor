# GET /openapi.json

**Audit result · Passed for registered routes**

Serves the generated OpenAPI 3.1.0 JSON document. The audited response used the application metadata `APIFlask` and version `0.1.0`.

## Request

~~~powershell
curl.exe -i http://127.0.0.1:5000/openapi.json
~~~

## Response

`200 OK` with `Content-Type: application/json`. The document contains the `openapi`, `info`, `paths` and `components` objects.

## Documented operations

| Path | Methods |
| --- | --- |
| `/api/health` | `GET` |
| `/api/v1/files/` | `GET`, `POST` |
| `/api/v1/files/{file_id}` | `GET`, `DELETE` |
| `/api/v1/files/{file_id}/stream` | `POST` |
| `/api/v1/logs/search` | `GET` |

## Verification

| Scenario | Observed |
| --- | --- |
| Fetch the document | `200` and valid, parseable JSON |
| Compare the document against the Flask route table | Five application paths and seven methods matched |
| Inspect the upload schema | Required binary `file` field under `multipart/form-data` |
| Inspect the search schema | All 25 query parameters present. The search handler's fallback `500` response is missing from the operation's response list. |
| Look for historical status updates | `PATCH` and `PUT` were absent. Direct requests returned `405`. |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `HEAD` had an empty body. |

[Application setup](../App/backend/app.py) · [Swagger UI](get-swagger-ui.md) · [Audit report](README.md)
