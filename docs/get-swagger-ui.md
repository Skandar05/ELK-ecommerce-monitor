# GET /docs

**Audit result · Passed for HTML delivery**

Serves the Swagger UI page for browsing and trying the OpenAPI operations. Open this URL on the backend service.

## Request

~~~powershell
curl.exe -i http://127.0.0.1:5000/docs
~~~

## Response

`200 OK` with `Content-Type: text/html; charset=utf-8`. The page contains the `SwaggerUIBundle` initializer and uses the backend OpenAPI document. [OpenAPI endpoint](get-openapi.md)

## Verification

| Scenario | Observed |
| --- | --- |
| Fetch Swagger UI HTML directly from the backend | `200`, correct content type and `SwaggerUIBundle` initializer |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `HEAD` had an empty body. |

The audit verified the HTML and OpenAPI responses independently. Its scope ended at HTTP delivery, before browser loading of the external UI assets.

[Application setup](../App/backend/app.py) · [Audit report](README.md)
