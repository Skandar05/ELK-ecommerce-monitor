from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId


@dataclass(frozen=True)
class SearchHistory:
    query: str
    filters: dict[str, Any]
    total_logs: int
    performed_at: datetime | None = None
    id: ObjectId | None = None

    COLLECTION = "search_history"

    def __post_init__(self):
        if self.performed_at is None:
            object.__setattr__(self, "performed_at", datetime.now(timezone.utc))
        elif self.performed_at.tzinfo is None:
            object.__setattr__(
                self,
                "performed_at",
                self.performed_at.replace(tzinfo=timezone.utc),
            )

    def to_document(self) -> dict[str, Any]:
        document = {
            "query": self.query,
            "filters": self.filters,
            "total_logs": self.total_logs,
            "performed_at": self.performed_at,
        }
        if self.id is not None:
            document["_id"] = self.id
        return document

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "SearchHistory":
        return cls(
            id=document["_id"],
            query=document.get("query", ""),
            filters=document.get("filters", {}),
            total_logs=document.get("total_logs", 0),
            performed_at=document.get("performed_at"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": str(self.id) if self.id is not None else None,
            "query": self.query,
            "filters": self.filters,
            "total_logs": self.total_logs,
            "performed_at": (
                self.performed_at.isoformat() if self.performed_at else None
            ),
        }
