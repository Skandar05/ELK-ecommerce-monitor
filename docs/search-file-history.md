# Search uploaded-file history

Searches file import records stored by the backend. This is separate from
`GET /api/v1/logs/search`, which searches log documents in Elasticsearch.

## Request

```http
GET /api/v1/files/history
```

### Query parameters

| Parameter | Optional | Description |
| --- | --- | --- |
| `q` | Yes | Case-insensitive substring of the uploaded filename. |
| `format` | Yes | One of `csv`, `json`, or `txt`. |
| `status` | Yes | One of `waiting`, `processing`, `completed`, or `failed`. |
| `from` | Yes | Inclusive `importDate` lower bound in ISO-8601 format. |
| `to` | Yes | Inclusive `importDate` upper bound in ISO-8601 format. |
| `page` | Yes | 1-based page number; defaults to `1`. |
| `size` | Yes | Results per page (1-100); defaults to `25`. |

Results are ordered by `importDate` descending. Pagination cannot exceed the
10,000-result window.

## Successful response

`200 OK`

```json
{
  "total": 12,
  "page": 1,
  "size": 25,
  "pages": 1,
  "results": [
    {
      "id": "65f0c4e7a9d8b2c1f3a45678",
      "filename": "application-logs.json",
      "format": "json",
      "importDate": "2026-12-09T10:00:00+00:00",
      "taille": 4096,
      "NbLog": 42,
      "status": "completed"
    }
  ]
}
```

## Errors

- `400 Bad Request` for invalid ISO-8601 bounds, reversed date ranges, or a
  request exceeding the pagination window.
- `422 Unprocessable Entity` for invalid format, status, page, or page size.
- `500 Internal Server Error` when the history query cannot be completed.
