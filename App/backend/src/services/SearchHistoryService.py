import math
import re

from src.models.SearchHistory import SearchHistory
from src.repositories.SearchHistoryRepo import SearchHistoryRepository


MAX_HISTORY_RESULT_WINDOW = 10_000


class SearchHistoryService:
    @staticmethod
    def record(query, filters, total_logs, history_id=None):
        search = SearchHistory(
            query=query,
            filters=filters,
            total_logs=total_logs,
        )
        if history_id:
            updated = SearchHistoryRepository.update(history_id, search)
            if updated is not None:
                return updated
        return SearchHistoryRepository.create(search)

    @staticmethod
    def search_history(parameters):
        page = parameters["page"]
        size = parameters["size"]
        offset = (page - 1) * size
        if offset + size > MAX_HISTORY_RESULT_WINDOW:
            raise ValueError(
                f"Pagination cannot exceed the {MAX_HISTORY_RESULT_WINDOW}-result window"
            )

        query = {}
        text = parameters.get("q", "").strip()
        if text:
            query["query"] = {"$regex": re.escape(text), "$options": "i"}

        records, total = SearchHistoryRepository.search(query, offset, size)
        return {
            "total": total,
            "page": page,
            "size": size,
            "pages": math.ceil(total / size) if total else 0,
            "results": [record.to_dict() for record in records],
        }

    @staticmethod
    def delete(search_id):
        if not SearchHistoryRepository.delete(search_id):
            raise ValueError("Search history entry not found")
