# GET /api/v1/files/

**Audit result · Passed**

Returns all file metadata records newest first, ordered by `importDate` descending. The response is a JSON array. The request takes no parameters or body.

## Request

~~~powershell
curl.exe -i http://127.0.0.1:5000/api/v1/files/
~~~

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | Records were read successfully | An array of file metadata objects, or `[]` for an empty collection |
| `500 Internal Server Error` | The metadata query fails | `{"error":"Failed to list files"}` |

Each array item uses the same fields as the file detail endpoint. [File metadata fields](get-file.md#metadata-fields)

## Verification

| Scenario | Observed |
| --- | --- |
| Empty MongoDB collection | `200` with `[]` |
| Five uploaded files | `200` with all five IDs and newest-first ordering |
| List after deleting a test upload | `200` with the deleted ID absent |
| Database unavailable in the application process | `500` with the documented error message |
| Request to `/api/v1/files` without the trailing slash | `308` redirect to `/api/v1/files/` |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `OPTIONS` listed `GET`, `HEAD`, `POST` and `OPTIONS`. |

[Route](../App/backend/src/routes/file_routes.py#L44) · [Metadata repository](../App/backend/src/repositories/FileRepo.py#L31) · [Audit report](README.md)
