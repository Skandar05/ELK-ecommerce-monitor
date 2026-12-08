# POST /api/v1/files/

**Audit result · Valid uploads passed. CSV and record validation have gaps.**

Stores an uploaded log file, creates a MongoDB metadata record and returns its ID. The initial status is `waiting`. Streaming is a separate request. [Stream a file](post-stream-file.md)

## Request

| Input | Requirement |
| --- | --- |
| Content type | `multipart/form-data` |
| Form field | One binary file in the required `file` field |
| Filename | 1–100 characters with a `.json`, `.csv` or `.txt` extension, matched case-insensitively |
| Encoding | UTF-8 with an optional BOM |
| Backend file size | Up to 100 MiB (104,857,600 bytes). The entire multipart request is capped at 101 MiB. |

~~~powershell
curl.exe -i -F "file=@audit-object.json" http://127.0.0.1:5000/api/v1/files/
~~~

JSON logs can be a single object, an array of objects or newline-delimited objects. `NbLog` counts the uploaded records, CSV rows with at least one nonblank value, or nonblank TXT lines. The CSV header is excluded.

## Responses

| HTTP status | Condition | Response fields |
| --- | --- | --- |
| `201 Created` | File and metadata saved | `message`, `id` and `file` |
| `400 Bad Request` | Unsupported filename, format or content | `error` |
| `413 Content Too Large` | File or request size cap exceeded | `error` |
| `422 Unprocessable Content` | The required multipart field is missing or invalid | `message` and field errors under `detail.files` |
| `500 Internal Server Error` | An upload operation fails. Also observed for one malformed CSV. | `error` |

Example `201` response from the audit.

~~~json
{
  "message": "File uploaded successfully; waiting for Logstash and Elasticsearch",
  "id": "6b18517a91fa0198ae24d608",
  "file": {
    "id": "6b18517a91fa0198ae24d608",
    "filename": "audit-object.json",
    "format": "json",
    "importDate": "2026-12-08T18:50:34.917000+00:00",
    "taille": 50.0,
    "NbLog": 1,
    "status": "waiting"
  }
}
~~~

## Verification

| Scenario | Observed |
| --- | --- |
| JSON object, JSON array, JSON Lines, CSV and TXT | `201` with the expected byte and record counts. MongoDB metadata and stored file bytes matched. |
| Uppercase `.JSON` extension | `201` with `format: json` and the submitted filename |
| Unsupported extension, malformed JSON, top-level JSON scalar, invalid TXT encoding, blank or overlong filename | `400` |
| Missing or incorrectly named multipart field | `422` |
| 100 MiB TXT file | `201` with `taille: 104857600.0` and `NbLog: 102400` |
| File one byte above 100 MiB, or request above the 101 MiB cap | `413`. No rejected upload remained on disk. |
| Failed metadata write | `500`. The uploaded file was cleaned up. |
| CSV header `a,b` followed by `,,extra` | **Unexpected `500`** with `Failed to upload file`. Invalid input is expected to return `400`. The temporary file was cleaned up. |
| Empty JSON array, header-only CSV or whitespace-only TXT | `201` with `NbLog: 0`. Streaming returned `400`. |
| JSON array or JSON Lines containing scalars, or a CSV with a nonnumeric `http_status` | `201`. Streaming rejected the records with `400`. |
| Request to `/api/v1/files` without the trailing slash | `308` redirect to `/api/v1/files/` |

The size tests went directly to Flask. The Kubernetes ingress manifest configures a smaller `10m` request body limit. [Ingress configuration](../k8s/ingress/ingress.yaml#L9)

[Route](../App/backend/src/routes/file_routes.py#L31) · [Upload service](../App/backend/src/services/FileService.py) · [Audit report](README.md)
