import logging
import math
from typing import Any

from elasticsearch import ApiError, TransportError
from flask import jsonify

from src.config import elasticsearch
from src.services.SearchHistoryService import SearchHistoryService


logger = logging.getLogger(__name__)
INDEX_PATTERN = "logs-ecom-v2-*"
MAX_RESULT_WINDOW = 10_000
FILTER_FIELDS = {
    "service": "service",
    "level": "level",
    "event_type": "event_type",
    "environment": "environment",
    "country": "country",
    "status": "status",
    "source_format": "source_format",
    "user_id": "user_id",
    "session_id": "session_id",
    "product_id": "product_id",
    "order_id": "order_id",
    "payment_id": "payment_id",
    "payment_method": "payment_method",
    "currency": "currency",
    "http_method": "http_method",
    "http_status": "http_status",
    "ip_address": "ip_address",
    "is_bot": "is_bot",
    "is_suspicious": "is_suspicious",
}


def _error_response(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def _build_query(parameters):
    must = []
    filters = []

    text = parameters.get("q", "").strip()
    if text:
        must.append({
            "bool": {
                "should": [
                    {
                        "multi_match": {
                            "query": text,
                            "fields": ["search_all", "message^3"],
                            "fuzziness": "AUTO",
                            "operator": "and",
                            "lenient": True,
                        }
                    },
                    {
                        "multi_match": {
                            "query": text,
                            "fields": ["search_all.partial"],
                            "operator": "and",
                            "boost": 0.5,
                        }
                    },
                    {
                        "multi_match": {
                            "query": text,
                            "fields": ["search_all^1", "message^4"],
                            "type": "phrase",
                            "boost": 4,
                        }
                    },
                ],
                "minimum_should_match": 1,
            }
        })

    message = parameters.get("message", "").strip()
    if message:
        filters.append({"match_phrase": {"message": message}})

    for parameter, field in FILTER_FIELDS.items():
        value = parameters.get(parameter)
        if isinstance(value, str):
            value = value.strip()
        if value is not None and value != "":
            filters.append({"term": {field: value}})

    date_range = {}
    if parameters.get("start"):
        date_range["gte"] = parameters["start"]
    if parameters.get("end"):
        date_range["lte"] = parameters["end"]
    if date_range:
        filters.append({"range": {"@timestamp": date_range}})

    if not must and not filters:
        return {"match_all": {}}

    boolean_query: dict[str, Any] = {}
    if must:
        boolean_query["must"] = must
    if filters:
        boolean_query["filter"] = filters
    return {"bool": boolean_query}


def _history_filters(parameters):
    excluded = {"q", "page", "size", "history_id"}
    return {
        key: value
        for key, value in parameters.items()
        if key not in excluded and value is not None and value != ""
    }


def search_logs(parameters):
    client = elasticsearch.elasticsearch_client
    if client is None:
        return _error_response("Elasticsearch is not available", 503)

    page = parameters["page"]
    size = parameters["size"]
    offset = (page - 1) * size
    if offset + size > MAX_RESULT_WINDOW:
        return _error_response(
            f"Pagination cannot exceed the {MAX_RESULT_WINDOW}-result window",
            400,
        )

    try:
        response = client.search(
            index=INDEX_PATTERN,
            query=_build_query(parameters),
            from_=offset,
            size=size,
            sort=[
                {"_score": "desc"},
                {"@timestamp": {"order": "desc", "unmapped_type": "date"}},
            ],
            track_total_hits=True,
        )
        total_hits = response["hits"]["total"]
        total = (
            total_hits["value"]
            if not isinstance(total_hits, int)
            else total_hits
        )
        results = [
            {
                "id": hit["_id"],
                "index": hit["_index"],
                "source": hit.get("_source", {}),
            }
            for hit in response["hits"]["hits"]
        ]
        try:
            SearchHistoryService.record(
                query=parameters.get("q", "").strip(),
                filters=_history_filters(parameters),
                total_logs=total,
                history_id=parameters.get("history_id"),
            )
        except Exception:
            logger.exception("Failed to record log search history")
    except ApiError as error:
        status = getattr(error.meta, "status", None)
        if status == 400:
            logger.info("Elasticsearch rejected search parameters: %s", error)
            return _error_response("Invalid search filters or date range", 400)
        logger.exception("Elasticsearch log search failed")
        return _error_response("Elasticsearch search failed", 502)
    except TransportError:
        logger.exception("Elasticsearch is unreachable during log search")
        return _error_response("Elasticsearch is unavailable", 502)
    except Exception:
        logger.exception("Unexpected error while searching logs")
        return _error_response("Failed to search logs", 500)

    return {
        "total": total,
        "page": page,
        "size": size,
        "pages": math.ceil(total / size) if total else 0,
        "results": results,
    }, 200