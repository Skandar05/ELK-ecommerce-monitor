import logging

from flask import jsonify

from src.services.SearchHistoryService import SearchHistoryService


logger = logging.getLogger(__name__)


def _error_response(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def get_search_history(parameters):
    try:
        return SearchHistoryService.search_history(parameters), 200
    except ValueError as error:
        return _error_response(str(error), 400)
    except Exception:
        logger.exception("Failed to load log search history")
        return _error_response("Failed to load log search history", 500)


def delete_search_history(search_id):
    try:
        SearchHistoryService.delete(search_id)
        return {"message": "Search history entry deleted"}, 200
    except ValueError as error:
        return _error_response(str(error), 404)
    except Exception:
        logger.exception("Failed to delete log search history")
        return _error_response("Failed to delete log search history", 500)
