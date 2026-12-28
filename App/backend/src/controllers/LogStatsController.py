import logging
from datetime import datetime, timedelta, timezone

from elasticsearch import ApiError, TransportError
from flask import jsonify

from src.config import elasticsearch
from src.controllers.SearchLogController import INDEX_PATTERN


logger = logging.getLogger(__name__)
MAX_SESSION_BUCKETS = 5_000
MAX_SESSION_STATUS_BUCKETS = 20


def _error_response(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def _parse_timestamp(value):
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError("Date bounds must be valid ISO-8601 timestamps") from None
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc)


def _isoformat(timestamp):
    return timestamp.isoformat().replace("+00:00", "Z")


def _resolve_period(parameters, now=None):
    now = now or datetime.now(timezone.utc)
    period = parameters.get("period")
    start_value = parameters.get("start")
    end_value = parameters.get("end")

    if bool(start_value) != bool(end_value):
        raise ValueError("Both 'from' and 'to' date bounds are required")
    if start_value and period not in (None, "custom"):
        raise ValueError("Use period=custom when providing date bounds")
    if start_value:
        period = "custom"

    if period is None:
        period = "all"

    if period == "all":
        start = datetime(1970, 1, 1, tzinfo=timezone.utc)
        end = now
        previous_start = end
        previous_end = end
    elif period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
        previous_start = start - timedelta(days=1)
        previous_end = end - timedelta(days=1)
    elif period in ("7d", "30d"):
        days = 7 if period == "7d" else 30
        duration = timedelta(days=days)
        end = now
        start = end - duration
        previous_end = start - timedelta(microseconds=1)
        previous_start = previous_end - duration
    elif period == "custom":
        if not start_value:
            raise ValueError("period=custom requires both 'from' and 'to'")
        start = _parse_timestamp(start_value)
        end = _parse_timestamp(end_value)
        if start >= end:
            raise ValueError("The 'from' date must be before the 'to' date")
        duration = end - start
        previous_end = start - timedelta(microseconds=1)
        previous_start = previous_end - duration
    else:
        raise ValueError("Unsupported period")

    if start is not None and end is not None and period != "custom":
        duration = end - start
    seconds = duration.total_seconds()
    if period == "all":
        interval = "year"
    elif seconds <= 24 * 60 * 60:
        interval = "hour"
    elif seconds <= 90 * 24 * 60 * 60:
        interval = "day"
    elif seconds <= 365 * 24 * 60 * 60:
        interval = "week"
    else:
        interval = "month"

    return {
        "period": period,
        "start": start,
        "end": end,
        "previous_start": previous_start,
        "previous_end": previous_end,
        "interval": interval,
    }


def _range_filter(start, end):
    return {
        "range": {
            "@timestamp": {
                "gte": _isoformat(start),
                "lte": _isoformat(end),
            },
        },
    }


def _window_aggregations(start, end, interval, include_details):
    aggregations = {
        "transactions": {"filter": {"term": {"event_type": "payment"}}},
        "orders": {"filter": {"term": {"event_type": "order"}}},
        "errors": {"filter": {"term": {"level": "ERROR"}}},
        "suspicious": {"filter": {"term": {"is_suspicious": True}}},
        "availability": {
            "filter": {"exists": {"field": "http_status"}},
            "aggs": {
                "server_errors": {
                    "filter": {
                        "range": {
                            "http_status": {"gte": 500, "lt": 600},
                        },
                    },
                },
            },
        },
        "processing_time": {
            "filter": {"term": {"event_type": "order"}},
            "aggs": {
                "average": {"avg": {"field": "processing_time_ms"}},
            },
        },
        "sessions": {
            "terms": {
                "field": "session_id",
                "size": MAX_SESSION_BUCKETS,
            },
            "aggs": {
                "statuses": {
                    "terms": {
                        "field": "status",
                        "size": MAX_SESSION_STATUS_BUCKETS,
                    },
                },
            },
        },
    }
    if not include_details:
        return aggregations

    histogram = {
        "field": "@timestamp",
        "calendar_interval": interval,
        "time_zone": "UTC",
        "min_doc_count": 0,
        "extended_bounds": {
            "min": _isoformat(start),
            "max": _isoformat(end),
        },
    }
    aggregations.update({
        "levels": {"terms": {"field": "level", "size": 20}},
        "services": {"terms": {"field": "service", "size": 10}},
        "error_types": {
            "filter": {"term": {"level": "ERROR"}},
            "aggs": {
                "types": {"terms": {"field": "event_type", "size": 10}},
            },
        },
        "transactions_timeline": {
            "filter": {"term": {"event_type": "payment"}},
            "aggs": {
                "buckets": {"date_histogram": histogram},
            },
        },
        "recent": {
            "top_hits": {
                "size": 6,
                "sort": [{"@timestamp": {"order": "desc"}}],
            },
        },
    })
    return aggregations


def _percentage(numerator, denominator):
    if denominator == 0:
        return None
    return round((numerator / denominator) * 100, 2)


def _percent_change(current, previous):
    if previous == 0:
        return None
    return round(((current - previous) / previous) * 100, 2)


def _point_change(current, previous):
    if current is None or previous is None:
        return None
    return round(current - previous, 2)


def _session_rates(session_buckets):
    checkout_sessions = 0
    converted_sessions = 0
    cart_sessions = 0
    abandoned_cart_sessions = 0
    for session in session_buckets:
        statuses = {
            bucket["key"]
            for bucket in session["statuses"]["buckets"]
        }
        if "checkout_started" in statuses:
            checkout_sessions += 1
            if "order_completed" in statuses:
                converted_sessions += 1
        if "add_to_cart" in statuses:
            cart_sessions += 1
            if "cart_abandoned" in statuses:
                abandoned_cart_sessions += 1
    return (
        _percentage(converted_sessions, checkout_sessions),
        _percentage(abandoned_cart_sessions, cart_sessions),
    )


def _window_summary(window):
    conversion_rate, cart_abandonment_rate = _session_rates(
        window["sessions"]["buckets"],
    )
    availability_count = window["availability"]["doc_count"]
    server_errors = window["availability"]["server_errors"]["doc_count"]
    average_processing = window["processing_time"]["average"]["value"]
    total_logs = window["doc_count"]
    errors = window["errors"]["doc_count"]

    return {
        "total_logs": total_logs,
        "transactions": window["transactions"]["doc_count"],
        "orders": window["orders"]["doc_count"],
        "errors": errors,
        "suspicious": window["suspicious"]["doc_count"],
        "error_rate": _percentage(errors, total_logs) or 0,
        "conversion_rate": conversion_rate,
        "cart_abandonment_rate": cart_abandonment_rate,
        "average_processing_time_ms": average_processing,
        "availability_rate": _percentage(
            availability_count - server_errors,
            availability_count,
        ),
    }


def _comparison(current, previous):
    return {
        "total_logs_percent": _percent_change(
            current["total_logs"],
            previous["total_logs"],
        ),
        "transactions_percent": _percent_change(
            current["transactions"],
            previous["transactions"],
        ),
        "errors_percent": _percent_change(
            current["errors"],
            previous["errors"],
        ),
        "suspicious_percent": _percent_change(
            current["suspicious"],
            previous["suspicious"],
        ),
        "conversion_rate_points": _point_change(
            current["conversion_rate"],
            previous["conversion_rate"],
        ),
        "cart_abandonment_rate_points": _point_change(
            current["cart_abandonment_rate"],
            previous["cart_abandonment_rate"],
        ),
        "average_processing_time_percent": _percent_change(
            current["average_processing_time_ms"],
            previous["average_processing_time_ms"],
        ) if (
            current["average_processing_time_ms"] is not None
            and previous["average_processing_time_ms"] is not None
        ) else None,
        "availability_rate_points": _point_change(
            current["availability_rate"],
            previous["availability_rate"],
        ),
    }


def get_log_stats(parameters):
    try:
        period = _resolve_period(parameters)
    except ValueError as error:
        return _error_response(str(error), 400)

    client = elasticsearch.elasticsearch_client
    if client is None:
        return _error_response("Elasticsearch is not available", 503)

    try:
        get_all = period["period"] == "all"
        response = client.search(
            index=INDEX_PATTERN,
            query=(
                {"match_all": {}}
                if get_all
                else _range_filter(period["previous_start"], period["end"])
            ),
            size=0,
            track_total_hits=False,
            aggs={
                "current": {
                    "filter": (
                        {"match_all": {}}
                        if get_all
                        else _range_filter(period["start"], period["end"])
                    ),
                    "aggs": _window_aggregations(
                        period["start"],
                        period["end"],
                        period["interval"],
                        True,
                    ),
                },
                "previous": {
                    "filter": (
                        {"match_none": {}}
                        if get_all
                        else _range_filter(
                            period["previous_start"],
                            period["previous_end"],
                        )
                    ),
                    "aggs": _window_aggregations(
                        period["previous_start"],
                        period["previous_end"],
                        period["interval"],
                        False,
                    ),
                },
            },
        )
        aggregations = response["aggregations"]
        current_window = aggregations["current"]
        previous_window = aggregations["previous"]
        current = _window_summary(current_window)
        previous = _window_summary(previous_window)
        partial = (
            len(current_window["sessions"]["buckets"]) >= MAX_SESSION_BUCKETS
            or len(previous_window["sessions"]["buckets"]) >= MAX_SESSION_BUCKETS
        )

        recent_hits = current_window["recent"]["hits"]["hits"]
        recent = [
            {
                "id": hit["_id"],
                "index": hit["_index"],
                "source": hit.get("_source") or {},
            }
            for hit in recent_hits
        ]
        return {
            "period": period["period"],
            "from": _isoformat(period["start"]),
            "to": _isoformat(period["end"]),
            "interval": period["interval"],
            "current": current,
            "previous": previous,
            "comparison": _comparison(current, previous),
            "partial": partial,
            "transactions_timeline": [
                {
                    "timestamp": bucket["key_as_string"],
                    "count": bucket["doc_count"],
                }
                for bucket in current_window[
                    "transactions_timeline"
                ]["buckets"]["buckets"]
            ],
            "levels": [
                {"name": bucket["key"], "count": bucket["doc_count"]}
                for bucket in current_window["levels"]["buckets"]
            ],
            "error_types": [
                {"name": bucket["key"], "count": bucket["doc_count"]}
                for bucket in current_window[
                    "error_types"
                ]["types"]["buckets"]
            ],
            "services": [
                {"name": bucket["key"], "count": bucket["doc_count"]}
                for bucket in current_window["services"]["buckets"]
            ],
            "recent": recent,
        }, 200
    except ApiError as error:
        status = getattr(error.meta, "status", None)
        if status == 400:
            logger.info("Elasticsearch rejected dashboard stats query: %s", error)
            return _error_response("Invalid stats date range", 400)
        logger.exception("Elasticsearch dashboard stats query failed")
        return _error_response("Elasticsearch stats query failed", 502)
    except TransportError:
        logger.exception("Elasticsearch is unreachable during dashboard stats query")
        return _error_response("Elasticsearch is unavailable", 502)
    except Exception:
        logger.exception("Unexpected error while calculating dashboard stats")
        return _error_response("Failed to calculate log statistics", 500)
