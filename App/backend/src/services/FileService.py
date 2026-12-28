import csv
from datetime import datetime, timezone
from itertools import islice
import math
import os
from pathlib import Path
import re
import uuid

from src.models.Files import File
from src.repositories.FileRepo import FileRepository
from src.services.log_file_parser import iter_log_records


MAX_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {".json", ".csv", ".txt"}
CHUNK_SIZE = 1024 * 1024
PREVIEW_LIMIT = 10
MAX_HISTORY_RESULT_WINDOW = 10_000


class FileTooLargeError(ValueError):
    pass


class StoredFileContentError(RuntimeError):
    pass


class FileService:
    @staticmethod
    def upload_file(stream, original_filename, upload_directory):
        if not original_filename or not original_filename.strip():
            raise ValueError("A filename is required")
        if len(original_filename) > 100:
            raise ValueError("Filename must be at most 100 characters")

        extension = Path(original_filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError("Only JSON, CSV, and TXT files are supported")

        upload_path = Path(upload_directory).resolve()
        upload_path.mkdir(parents=True, exist_ok=True)
        unique_name = f"{uuid.uuid4().hex}{extension}"
        temporary_path = upload_path / f".{unique_name}.uploading"
        stored_path = upload_path / unique_name
        size_bytes = 0

        try:
            with temporary_path.open("wb") as target:
                while True:
                    chunk = stream.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    size_bytes += len(chunk)
                    if size_bytes > MAX_UPLOAD_BYTES:
                        raise FileTooLargeError("File exceeds the 100 MB size limit")
                    target.write(chunk)

            log_count = FileService._count_logs(temporary_path, extension)
            file_record = File.from_upload(
                filename=original_filename,
                file_format=extension[1:],
                size_bytes=size_bytes,
                log_count=log_count,
                storage_name=unique_name,
            )
            os.replace(temporary_path, stored_path)
            try:
                return FileRepository.create(file_record)
            except Exception:
                stored_path.unlink(missing_ok=True)
                raise
        except Exception:
            temporary_path.unlink(missing_ok=True)
            raise

    @staticmethod
    def _count_logs(path, extension):
        try:
            record_count = sum(
                1
                for _ in iter_log_records(path, extension.lstrip(".").lower())
            )
        except (csv.Error, UnicodeDecodeError) as error:
            raise ValueError(f"Unable to parse uploaded {extension[1:].upper()} file") from error
        if record_count == 0:
            raise ValueError("File contains no log records")
        return record_count

    @staticmethod
    def get_files():
        return FileRepository.find_all()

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
        filename = parameters.get("q", "").strip()
        if filename:
            query["filename"] = {
                "$regex": re.escape(filename),
                "$options": "i",
            }

        for field in ("format", "status"):
            value = parameters.get(field)
            if value:
                query[field] = value

        import_date = {}
        for parameter, operator in (("start", "$gte"), ("end", "$lte")):
            value = parameters.get(parameter)
            if value:
                try:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError as error:
                    raise ValueError(
                        f"{parameter} must be an ISO-8601 date-time"
                    ) from error
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                import_date[operator] = parsed.astimezone(timezone.utc)

        if "$gte" in import_date and "$lte" in import_date:
            if import_date["$gte"] > import_date["$lte"]:
                raise ValueError("'from' must be earlier than or equal to 'to'")
        if import_date:
            query["importDate"] = import_date

        files, total = FileRepository.search_history(query, offset, size)
        return {
            "total": total,
            "page": page,
            "size": size,
            "pages": math.ceil(total / size) if total else 0,
            "results": [file.to_dict() for file in files],
        }

    @staticmethod
    def get_file(file_id):
        file = FileRepository.find_by_id(file_id)
        if file is None:
            raise ValueError("File not found")
        return file

    @staticmethod
    def preview_file(file_id, upload_directory):
        file = FileService.get_file(file_id)
        root = Path(upload_directory).resolve()
        stored_path = (root / file.storageName).resolve()
        if stored_path.parent != root:
            raise RuntimeError("Stored file path is outside the upload directory")
        if not stored_path.is_file():
            raise FileNotFoundError("Stored upload file not found")

        records = iter_log_records(stored_path, file.format)
        try:
            sample = list(islice(records, PREVIEW_LIMIT + 1))
        except (csv.Error, UnicodeDecodeError, ValueError) as error:
            raise StoredFileContentError(
                f"Stored {file.format.upper()} file could not be parsed"
            ) from error
        finally:
            records.close()

        lines = sample[:PREVIEW_LIMIT]
        return {
            "id": str(file.id),
            "filename": file.filename,
            "format": file.format,
            "total_logs": file.NbLog,
            "preview_count": len(lines),
            "has_more": len(sample) > PREVIEW_LIMIT,
            "lines": lines,
        }

    @staticmethod
    def update_file(file_id, data):
        updates = File.status_update(data)
        file = FileRepository.update(file_id, updates)
        if file is None:
            raise ValueError("File not found")
        return file

    @staticmethod
    def delete_file(file_id, upload_directory):
        file = FileService.get_file(file_id)
        root = Path(upload_directory).resolve()
        stored_path = (root / file.storageName).resolve() if file.storageName else None
        if stored_path is not None and stored_path.parent != root:
            raise RuntimeError("Stored file path is outside the upload directory")
        if not FileRepository.delete(file_id):
            raise ValueError("File not found")
        if stored_path is not None:
            stored_path.unlink(missing_ok=True)
