# GET /api/v1/files/{file_id}

**Audit result · Passed**

Retrieves file metadata and its current ingestion status. Supply the `id` returned by the upload request as the `file_id` path parameter. The ID is a 24-character hexadecimal MongoDB ObjectId.

## Request

~~~powershell
$fileId = "<id from the upload response>"
curl.exe -i "http://127.0.0.1:5000/api/v1/files/$fileId"
~~~

## Metadata fields

| Field | JSON type | Meaning |
| --- | --- | --- |
| `id` | String | MongoDB ObjectId as text |
| `filename` | String | Original upload filename recorded by the service |
| `format` | String | `json`, `csv` or `txt` |
| `importDate` | String | ISO 8601 timestamp in UTC |
| `taille` | Number | Uploaded size in bytes, serialized as a floating-point number |
| `NbLog` | Integer | Record count computed during upload |
| `status` | String | `waiting`, `processing`, `completed` or `failed` |

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | The record exists | One metadata object |
| `404 Not Found` | Malformed ID, nonexistent ID or deleted record | `{"error":"File not found"}` |
| `500 Internal Server Error` | The metadata query fails | `{"error":"Failed to retrieve file"}` |

~~~json
{
  "id": "6b18517a91fa0198ae24d608",
  "filename": "audit-object.json",
  "format": "json",
  "importDate": "2026-12-08T18:50:34.917000+00:00",
  "taille": 50.0,
  "NbLog": 1,
  "status": "waiting"
}
~~~

## Verification

| Scenario | Observed |
| --- | --- |
| Retrieve a fresh upload | `200` and the same metadata as the upload response |
| Retrieve after a successful Logstash send | `200` with `status: completed` |
| Retrieve using malformed, nonexistent or deleted ID | `404` |
| Database unavailable in the application process | `500` with the documented error message |
| Automatic `HEAD` and `OPTIONS` | Both returned `200` for an existing ID. `OPTIONS` listed `GET`, `HEAD`, `DELETE` and `OPTIONS`. |

[Route](../App/backend/src/routes/file_routes.py#L51) · [Response schema](../App/backend/src/schemas/file_schema.py) · [Audit report](README.md)
