# GET /docs/oauth2-redirect

**Audit result · Passed for HTML delivery**

Serves APIFlask's Swagger UI OAuth callback page. The callback is a supporting route for Swagger UI when an OAuth provider is configured.

## Request

~~~powershell
curl.exe -i http://127.0.0.1:5000/docs/oauth2-redirect
~~~

## Response

`200 OK` with `Content-Type: text/html; charset=utf-8`. The HTML contains the `swaggerUIRedirectOauth2` callback script.

## Verification

| Scenario | Observed |
| --- | --- |
| Fetch callback HTML directly from the backend | `200`, correct content type and callback script present |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `HEAD` had an empty body. |

The audit covered the callback page response. Provider authentication and token exchange were outside the HTTP checks.

[Application setup](../App/backend/app.py) · [Swagger UI](get-swagger-ui.md) · [Audit report](README.md)
