import csv
import json
import os
from pathlib import Path
import uuid

from src.models.Files import File
from src.repositories.FileRepo import FileRepository


MAX_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {".json", ".csv", ".txt"}
CHUNK_SIZE = 1024 * 1024


class FileTooLargeError(ValueError):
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
            if extension == ".json":
                return FileService._count_json_logs(path)
            if extension == ".csv":
                with path.open("r", encoding="utf-8-sig", newline="") as source:
                    rows = csv.DictReader(source)
                    return sum(
                        1
                        for row in rows
                        if any(value is not None and value.strip() for value in row.values())
                    )
            with path.open("r", encoding="utf-8-sig") as source:
                return sum(1 for line in source if line.strip())
        except (csv.Error, UnicodeDecodeError) as error:
            raise ValueError(f"Unable to parse uploaded {extension[1:].upper()} file") from error

    @staticmethod
    def _count_json_logs(path):
        try:
            with path.open("r", encoding="utf-8-sig") as source:
                data = json.load(source)
            if isinstance(data, list):
                return len(data)
            if isinstance(data, dict):
                return 1
            raise ValueError("JSON log data must be an object or an array of objects")
        except json.JSONDecodeError as document_error:
            count = 0
            try:
                with path.open("r", encoding="utf-8-sig") as source:
                    for line_number, line in enumerate(source, start=1):
                        if line.strip():
                            json.loads(line)
                            count += 1
            except (json.JSONDecodeError, UnicodeDecodeError) as line_error:
                raise ValueError(
                    f"Invalid JSON or JSON Lines content at line {line_number}"
                ) from line_error
            if count:
                return count
            raise ValueError("JSON file contains no log records") from document_error

    @staticmethod
    def get_files():
        return FileRepository.find_all()

    @staticmethod
    def get_file(file_id):
        file = FileRepository.find_by_id(file_id)
        if file is None:
            raise ValueError("File not found")
        return file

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
