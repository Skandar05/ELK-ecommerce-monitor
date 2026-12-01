from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId


@dataclass(frozen=True)
class File:
    filename: str
    format: str
    taille: float
    NbLog: int
    storageName: str
    status: str = "waiting"
    importDate: datetime | None = None
    id: ObjectId | None = None

    COLLECTION = "files"
    UPDATABLE_FIELDS = frozenset({"status"})
    FORMATS = frozenset({"csv", "json", "txt"})
    STATUSES = frozenset({"waiting", "processing", "completed", "failed"})

    def __post_init__(self):
        if self.importDate is None:
            object.__setattr__(self, "importDate", datetime.now(timezone.utc))
        elif self.importDate.tzinfo is None:
            object.__setattr__(
                self,
                "importDate",
                self.importDate.replace(tzinfo=timezone.utc),
            )

    @classmethod
    def from_upload(
        cls,
        filename: str,
        file_format: str,
        size_bytes: int,
        log_count: int,
        storage_name: str,
    ) -> "File":
        if not isinstance(filename, str) or not filename.strip() or len(filename) > 100:
            raise ValueError("Filename must be a non-empty string of at most 100 characters")
        if file_format not in cls.FORMATS:
            raise ValueError("Unsupported file format")
        if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or size_bytes < 0:
            raise ValueError("File size must be a non-negative integer")
        if isinstance(log_count, bool) or not isinstance(log_count, int) or log_count < 0:
            raise ValueError("Log count must be a non-negative integer")
        if not isinstance(storage_name, str) or not storage_name:
            raise ValueError("Stored filename is required")
        return cls(
            filename=filename.strip(),
            format=file_format,
            taille=float(size_bytes),
            NbLog=log_count,
            storageName=storage_name,
        )

    @classmethod
    def status_update(cls, payload: Any) -> dict[str, str]:
        if not isinstance(payload, dict):
            raise ValueError("A JSON object is required")
        unknown = set(payload) - cls.UPDATABLE_FIELDS
        if unknown:
            raise ValueError("Unsupported field(s): " + ", ".join(sorted(unknown)))
        return {"status": cls._validate_status(payload.get("status"))}

    @classmethod
    def _validate_status(cls, value: Any) -> str:
        if not isinstance(value, str) or value not in cls.STATUSES:
            raise ValueError(
                "status must be one of: waiting, processing, completed, failed"
            )
        return value

    def to_document(self) -> dict[str, Any]:
        document = {
            "filename": self.filename,
            "format": self.format,
            "storageName": self.storageName,
            "importDate": self.importDate,
            "taille": self.taille,
            "NbLog": self.NbLog,
            "status": self.status,
        }
        if self.id is not None:
            document["_id"] = self.id
        return document

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "File":
        return cls(
            id=document["_id"],
            filename=document["filename"],
            format=document["format"],
            storageName=document.get("storageName", ""),
            importDate=document.get("importDate"),
            taille=document["taille"],
            NbLog=document["NbLog"],
            status=document.get("status", "waiting"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": str(self.id) if self.id is not None else None,
            "filename": self.filename,
            "format": self.format,
            "importDate": self.importDate.isoformat() if self.importDate else None,
            "taille": float(str(self.taille)),
            "NbLog": self.NbLog,
            "status": self.status,
        }
