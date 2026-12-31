from apiflask import APIBlueprint, Schema
from apiflask.fields import Boolean, Float, Integer, List, Nested, Raw, String
from src.security_decorators import auth_required, roles_accepted
from marshmallow import validate

from src.controllers.LogStatsController import get_log_stats


class LogStatsQuerySchema(Schema):
    period = String(
        validate=validate.OneOf(["all", "today", "7d", "30d", "custom"]),
        metadata={
            "description": (
                "Optional time window in UTC: all, today, 7d, 30d, or custom. "
                "Defaults to all."
            ),
        },
    )
    start = String(
        data_key="from",
        metadata={"description": "Inclusive custom range lower bound, ISO-8601."},
    )
    end = String(
        data_key="to",
        metadata={"description": "Inclusive custom range upper bound, ISO-8601."},
    )


class StatsSummarySchema(Schema):
    total_logs = Integer(
        required=True,
        metadata={"description": "Number of matching log documents."},
    )
    transactions = Integer(
        required=True,
        metadata={"description": "Count of event_type=payment events."},
    )
    orders = Integer(
        required=True,
        metadata={"description": "Count of event_type=order events."},
    )
    errors = Integer(
        required=True,
        metadata={"description": "Count of events with level=ERROR."},
    )
    suspicious = Integer(
        required=True,
        metadata={"description": "Count of events with is_suspicious=true."},
    )
    error_rate = Float(required=True)
    conversion_rate = Float(
        allow_none=True,
        required=True,
        metadata={
            "description": (
                "Checkout sessions that also contain order_completed, "
                "as a percentage."
            ),
        },
    )
    cart_abandonment_rate = Float(
        allow_none=True,
        required=True,
        metadata={
            "description": (
                "Sessions with add_to_cart that also contain cart_abandoned, "
                "as a percentage."
            ),
        },
    )
    average_processing_time_ms = Float(
        allow_none=True,
        required=True,
        metadata={"description": "Average processing_time_ms for order events."},
    )
    availability_rate = Float(
        allow_none=True,
        required=True,
        metadata={
            "description": (
                "HTTP availability proxy: non-5xx responses divided by "
                "events containing http_status."
            ),
        },
    )


class StatsComparisonSchema(Schema):
    total_logs_percent = Float(allow_none=True, required=True)
    transactions_percent = Float(allow_none=True, required=True)
    errors_percent = Float(allow_none=True, required=True)
    suspicious_percent = Float(allow_none=True, required=True)
    conversion_rate_points = Float(allow_none=True, required=True)
    cart_abandonment_rate_points = Float(allow_none=True, required=True)
    average_processing_time_percent = Float(allow_none=True, required=True)
    availability_rate_points = Float(allow_none=True, required=True)


class StatsBucketSchema(Schema):
    name = String(required=True)
    count = Integer(required=True)


class StatsTimelineSchema(Schema):
    timestamp = String(required=True)
    count = Integer(required=True)


class StatsRecentSchema(Schema):
    id = String(required=True)
    index = String(required=True)
    source = Raw(required=True)


class LogStatsResponseSchema(Schema):
    period = String(required=True)
    start = String(data_key="from", required=True)
    end = String(data_key="to", required=True)
    interval = String(required=True)
    current = Nested(StatsSummarySchema, required=True)
    previous = Nested(StatsSummarySchema, required=True)
    comparison = Nested(StatsComparisonSchema, required=True)
    partial = Boolean(required=True)
    transactions_timeline = List(Nested(StatsTimelineSchema), required=True)
    levels = List(Nested(StatsBucketSchema), required=True)
    error_types = List(Nested(StatsBucketSchema), required=True)
    services = List(Nested(StatsBucketSchema), required=True)
    recent = List(Nested(StatsRecentSchema), required=True)


log_stats_bp = APIBlueprint(
    "log_stats",
    __name__,
    url_prefix="/api/v1/logs",
    tag="Logs",
)


@log_stats_bp.get("/stats")
@log_stats_bp.input(LogStatsQuerySchema, location="query")
@log_stats_bp.output(LogStatsResponseSchema)
@log_stats_bp.doc(responses={
    400: "Invalid period or ISO-8601 date range",
    422: "Invalid statistics query parameters",
    502: "Elasticsearch stats query failed",
    503: "Elasticsearch is not available",
    500: "Unexpected statistics failure",
})
@auth_required()
@roles_accepted("admin", "analyste")
def log_stats(query_data):
    return get_log_stats(query_data)
