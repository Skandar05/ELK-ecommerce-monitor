from apiflask import APIBlueprint, Schema
from apiflask.fields import Boolean, Integer, List, Nested, Raw, String
from src.security_decorators import auth_required, roles_accepted, roles_required
from marshmallow import validate

from src.controllers.SearchLogController import search_logs as search_logs_controller


class SearchLogQuerySchema(Schema):
    q = String(
        load_default="",
        metadata={
            "description": (
                "Full-text search with partial-word, fuzzy, and phrase matching "
                "across indexed log text."
            )
        },
    )
    service = String()
    message = String(
        metadata={"description": "Phrase filter on the log message."},
    )
    level = String()
    event_type = String()
    environment = String()
    country = String()
    status = String()
    source_format = String()
    user_id = String()
    session_id = String()
    product_id = String()
    order_id = String()
    payment_id = String()
    payment_method = String()
    currency = String()
    http_method = String()
    http_status = Integer()
    ip_address = String()
    is_bot = Boolean()
    is_suspicious = Boolean()
    start = String(
        data_key="from",
        metadata={"description": "Inclusive @timestamp lower bound."},
    )
    end = String(
        data_key="to",
        metadata={"description": "Inclusive @timestamp upper bound."},
    )
    page = Integer(
        load_default=1,
        validate=validate.Range(min=1),
        metadata={"description": "1-based result page."},
    )
    size = Integer(
        load_default=25,
        validate=validate.Range(min=1, max=100),
        metadata={"description": "Page size (1-100)."},
    )
    history_id = String(
        load_default=None,
        metadata={
            "description": (
                "Existing search-history identifier to update instead of "
                "creating a new entry."
            )
        },
    )


class SearchLogResultSchema(Schema):
    id = String(required=True)
    index = String(required=True)
    source = Raw(required=True)


class SearchLogsResponseSchema(Schema):
    total = Integer(required=True)
    page = Integer(required=True)
    size = Integer(required=True)
    pages = Integer(required=True)
    results = List(Nested(SearchLogResultSchema), required=True)


class SearchHistoryRecordSchema(Schema):
    id = String(required=True)
    query = String(required=True)
    filters = Raw(required=True)
    total_logs = Integer(required=True)
    performed_at = String(required=True)


class SearchHistoryQuerySchema(Schema):
    q = String(load_default="")
    page = Integer(load_default=1, validate=validate.Range(min=1))
    size = Integer(
        load_default=25,
        validate=validate.Range(min=1, max=100),
    )


class SearchHistoryResponseSchema(Schema):
    total = Integer(required=True)
    page = Integer(required=True)
    size = Integer(required=True)
    pages = Integer(required=True)
    results = List(Nested(SearchHistoryRecordSchema), required=True)


class SearchHistoryDeleteResponseSchema(Schema):
    message = String(required=True)


search_log_bp = APIBlueprint(
    "search_logs",
    __name__,
    url_prefix="/api/v1/logs",
    tag="Logs",
)


@search_log_bp.get("/search")
@search_log_bp.input(SearchLogQuerySchema, location="query")
@search_log_bp.output(SearchLogsResponseSchema)
@search_log_bp.doc(responses={
    400: "Invalid search filters, date range, or pagination",
    422: "Invalid search parameters",
    502: "Elasticsearch search failed",
    503: "Elasticsearch is not available",
    500: "Unexpected search failure",
})
@auth_required()
@roles_accepted("admin", "analyste")
def search_logs(query_data):
    return search_logs_controller(query_data)


@search_log_bp.get("/search/history")
@search_log_bp.input(SearchHistoryQuerySchema, location="query")
@search_log_bp.output(SearchHistoryResponseSchema)
@search_log_bp.doc(responses={500: "Search history could not be loaded"})
@auth_required()
@roles_accepted("admin", "analyste")
def search_history(query_data):
    from src.controllers.SearchHistoryController import get_search_history

    return get_search_history(query_data)


@search_log_bp.delete("/search/history/<search_id>")
@search_log_bp.output(SearchHistoryDeleteResponseSchema)
@search_log_bp.doc(responses={404: "Search history entry not found"})
@auth_required()
@roles_accepted("admin", "analyste")
def delete_search_history(search_id):
    from src.controllers.SearchHistoryController import delete_search_history

    return delete_search_history(search_id)