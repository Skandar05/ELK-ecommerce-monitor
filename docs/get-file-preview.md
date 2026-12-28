# Get file log preview

Returns up to the first 10 parsed log records for an uploaded file.

## Request

```http
GET /api/v1/files/{file_id}/preview
```

Replace `{file_id}` with the ID returned by the file upload endpoint. The preview
uses the original uploaded file and supports the same JSON, CSV, and TXT formats
as file ingestion.

## Successful response

`200 OK`

```json
{
  "id": "65f0c4e7a9d8b2c1f3a45678",
  "filename": "application-logs.json",
  "format": "json",
  "total_logs": 42,
  "preview_count": 10,
  "has_more": true,
  "lines": [
    {
      "timestamp": "2026-12-09T10:00:00Z",
      "service": "checkout",
      "message": "Order created"
    }
  ]
}
```

`lines` contains parsed records, not raw physical file lines. It contains fewer
than 10 items when the file has fewer records. `total_logs` is the record count
stored for the uploaded file, and `has_more` indicates whether additional
records remain after the preview.

## Errors

- `404 Not Found` when the file ID does not exist or its uploaded content is
  missing.
- `500 Internal Server Error` when the stored content cannot be read or parsed.
