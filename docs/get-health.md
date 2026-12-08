# GET /api/health

**Audit result · Passed in route tests**

Checks MongoDB, Elasticsearch and Redis in that order. The first unsuccessful check returns an unhealthy response. The readiness check covers those three connections.

## Request

~~~powershell
curl.exe -i http://127.0.0.1:5000/api/health
~~~

The request takes no parameters or body.

## Responses

| HTTP status | Condition | JSON response |
| --- | --- | --- |
| `200 OK` | All three services respond to their checks | `{"mongo":"healthy","elasticsearch":"healthy","redis":"healthy"}` |
| `500 Internal Server Error` | A client is unavailable or its check fails | `{"status":"unhealthy","error":"MongoDB is not connected"}`, for example |

## Verification

| Scenario | Observed |
| --- | --- |
| Healthy dependency clients | `200` with all three services marked `healthy` |
| MongoDB client unavailable | `500` with `MongoDB is not connected` |
| Elasticsearch client unavailable | `500` with `Elasticsearch is not connected` |
| Redis client unavailable | `500` with `Redis is not connected` |
| Automatic `HEAD` and `OPTIONS` | Both returned `200`. `HEAD` had an empty body. |

The test harness supplied healthy clients and then cleared each client in turn to exercise the unhealthy responses. The health checks were not run against live MongoDB or Redis credentials in this audit.

[Route registration](../App/backend/app.py#L31) · [Dependency checks](../App/backend/src/routes/healthRoute.py) · [Audit report](README.md)
