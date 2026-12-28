# DELETE /api/v1/files/{file_id}

**Audit result · Passed**

Deletes the MongoDB metadata record and its stored upload if the file is present. The `file_id` is the ID returned by the upload request. The request takes no body.

## Request

~~~powershell
$fileId = "<id of a test upload>"
curl.exe -i -X DELETE "http://127.0.0.1:5000/api/v1/files/$fileId"
~~~

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | Metadata deleted and stored upload removed if present | `{"message":"File deleted successfully"}` |
| `404 Not Found` | Malformed ID or missing metadata record | `{"error":"File not found"}` |
| `500 Internal Server Error` | A metadata or file operation fails | `{"error":"Failed to delete file"}` |

## Verification

| Scenario | Observed |
| --- | --- |
| Delete an uploaded test file | `200`. The repository record and matching file on disk were both removed. |
| Fetch or delete the same ID again | `404` |
| Malformed or nonexistent ID | `404` |
| Database access failure | `500` with the documented error message |

[Route](../App/backend/src/routes/file_routes.py#L59) · [Delete service](../App/backend/src/services/FileService.py#L132) · [Audit report](README.md)
