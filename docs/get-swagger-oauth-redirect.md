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
| Fetch callback HTML from the Flask test client | `200` |
| OAuth token exchange | Not attempted; no provider credentials were used. |

The audit covered the callback page response. Provider authentication and token exchange were outside the HTTP checks.

[Application setup](../App/backend/app.py) · [Swagger UI](get-swagger-ui.md) · [Audit report](README.md)
