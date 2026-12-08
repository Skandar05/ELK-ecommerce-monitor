import csv
import json
import logging
import os
from pathlib import Path
import socket

from flask import current_app, jsonify

from src.services.FileService import FileService


logger = logging.getLogger(__name__)
CHUNK_SIZE = 64 * 1024
INTEGER_FIELDS = {
    "http_status",
    "response_time_ms",
    "db_latency_ms",
    "processing_time_ms",
}
BOOLEAN_FIELDS = {"is_bot", "is_suspicious"}


class _JsonValueReader:
    def __init__(self, source):
        self.source = source
        self.buffer = ""
        self.finished = False
        self.decoder = json.JSONDecoder()

    def _fill(self):
        chunk = self.source.read(CHUNK_SIZE)
        if chunk:
            self.buffer += chunk
        else:
            self.finished = True

    def _skip_whitespace(self):
        while True:
            self.buffer = self.buffer.lstrip()
            if self.buffer or self.finished:
                return
            self._fill()

    def peek(self):
        self._skip_whitespace()
        return self.buffer[0] if self.buffer else None

    def consume(self, expected):
        if self.peek() != expected:
            raise ValueError(f"Expected '{expected}' in JSON log data")
        self.buffer = self.buffer[1:]

    def read_value(self):
        self._skip_whitespace()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer)
            except json.JSONDecodeError as error:
                if self.finished:
                    raise ValueError("Invalid JSON log data") from error
                self._fill()
            else:
                self.buffer = self.buffer[end:]
                return value


def _iter_json_records(path):
    with path.open("r", encoding="utf-8-sig") as source:
        reader = _JsonValueReader(source)
        first = reader.peek()
        if first is None:
            return

        if first == "[":
            reader.consume("[")
            if reader.peek() == "]":
                reader.consume("]")
                if reader.peek() is not None:
                    raise ValueError("Unexpected content after JSON array")
                return

            while True:
                event = reader.read_value()
                if not isinstance(event, dict):
                    raise ValueError("JSON log records must be objects")
                yield event

                separator = reader.peek()
                if separator == ",":
                    reader.consume(",")
                elif separator == "]":
                    reader.consume("]")
                    if reader.peek() is not None:
                        raise ValueError("Unexpected content after JSON array")
                    return
                else:
                    raise ValueError("Expected ',' or ']' in JSON array")
        else:
            while reader.peek() is not None:
                event = reader.read_value()
                if not isinstance(event, dict):
                    raise ValueError("JSON log records must be objects")
                yield event


def _parse_csv_value(name, value):
    if value == "":
        return None
    if name in INTEGER_FIELDS:
        try:
            return int(value)
        except ValueError as error:
            raise ValueError(f"Invalid integer value for CSV field '{name}'") from error
    if name == "amount":
        try:
            return float(value)
        except ValueError as error:
            raise ValueError("Invalid numeric value for CSV field 'amount'") from error
    if name in BOOLEAN_FIELDS:
        normalized = value.lower()
        if normalized not in {"true", "false"}:
            raise ValueError(f"Invalid boolean value for CSV field '{name}'")
        return normalized == "true"
    if name == "tags":
        return [tag for tag in value.split(",") if tag]
    if name == "extra_data":
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as error:
            raise ValueError("Invalid JSON in CSV field 'extra_data'") from error
        if not isinstance(decoded, dict):
            raise ValueError("CSV field 'extra_data' must contain a JSON object")
        return decoded
    return value


def _iter_csv_records(path):
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            return
        for row in reader:
            if None in row:
                raise ValueError("CSV row contains more values than its header")
            event = {
                name: _parse_csv_value(name, value)
                for name, value in row.items()
                if value is not None
            }
            if "timestamp" in event and "@timestamp" not in event:
                event["@timestamp"] = event.pop("timestamp")
            yield event


def _iter_text_records(path):
    with path.open("r", encoding="utf-8-sig") as source:
        for line in source:
            message = line.strip()
            if message:
                yield {"message": message, "level": "INFO"}


def _iter_records(path, file_format):
    if file_format == "json":
        return _iter_json_records(path)
    if file_format == "csv":
        return _iter_csv_records(path)
    if file_format == "txt":
        return _iter_text_records(path)
    raise ValueError("Unsupported stored file format")


def _error_response(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def _mark_failed(file_id):
    try:
        FileService.update_file(file_id, {"status": "failed"})
    except Exception:
        logger.exception("Failed to mark file %s as failed after stream error", file_id)


def stream_file_to_logstash(file_id):
    try:
        file_record = FileService.get_file(file_id)
    except ValueError as error:
        return _error_response(str(error), 404)
    except Exception:
        logger.exception("Failed to retrieve file %s for streaming", file_id)
        return _error_response("Failed to retrieve file for streaming", 500)

    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    stored_path = (upload_root / file_record.storageName).resolve()
    if stored_path.parent != upload_root:
        logger.error("Stored path for file %s is outside the upload directory", file_id)
        return _error_response("Stored file path is invalid", 500)
    if not stored_path.is_file():
        return _error_response("Stored upload file not found", 404)

    try:
        port = int(os.getenv("LOGSTASH_PORT", "5000"))
        if not 1 <= port <= 65535:
            raise ValueError("LOGSTASH_PORT must be between 1 and 65535")
    except ValueError:
        logger.exception("Invalid Logstash port configuration")
        return _error_response("Logstash is not configured correctly", 500)

    try:
        FileService.update_file(file_id, {"status": "processing"})
    except ValueError as error:
        status = 404 if str(error) == "File not found" else 400
        return _error_response(str(error), status)
    except Exception:
        logger.exception("Failed to mark file %s as processing", file_id)
        return _error_response("Failed to start file streaming", 500)

    record_count = 0
    try:
        host = os.getenv("LOGSTASH_HOST", "logstash")
        with socket.create_connection((host, port), timeout=10) as connection:
            for event in _iter_records(stored_path, file_record.format):
                event["source_format"] = file_record.format
                event["source_file"] = file_record.filename
                payload = json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n"
                connection.sendall(payload)
                record_count += 1

            if record_count == 0:
                raise ValueError("File contains no log records")
            connection.shutdown(socket.SHUT_WR)

        FileService.update_file(file_id, {"status": "completed"})
    except ValueError as error:
        _mark_failed(file_id)
        return _error_response(str(error), 400)
    except OSError:
        _mark_failed(file_id)
        logger.exception("Failed to stream file %s to Logstash", file_id)
        return _error_response("Could not send log records to Logstash", 502)
    except Exception:
        _mark_failed(file_id)
        logger.exception("Failed to stream file %s to Logstash", file_id)
        return _error_response("Failed to stream file to Logstash", 500)

    return {
        "message": (
            "Log records were sent to Logstash; Elasticsearch indexing is asynchronous"
        ),
        "streamed": record_count,
    }, 200
