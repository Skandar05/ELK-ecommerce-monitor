import csv
import json
import math
from datetime import datetime
from pathlib import Path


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


def _validate_event(event):
    for field in INTEGER_FIELDS:
        value = event.get(field)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            raise ValueError(f"JSON log field '{field}' must be an integer")

    amount = event.get("amount")
    if amount is not None:
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise ValueError("Log field 'amount' must be a finite number")
        try:
            is_finite = math.isfinite(amount)
        except OverflowError:
            is_finite = False
        if not is_finite:
            raise ValueError("Log field 'amount' must be a finite number")

    for field in BOOLEAN_FIELDS:
        value = event.get(field)
        if value is not None and not isinstance(value, bool):
            raise ValueError(f"JSON log field '{field}' must be a boolean")

    tags = event.get("tags")
    if tags is not None and (
        not isinstance(tags, list)
        or any(not isinstance(tag, str) for tag in tags)
    ):
        raise ValueError("Log field 'tags' must be an array of strings")

    extra_data = event.get("extra_data")
    if extra_data is not None and not isinstance(extra_data, dict):
        raise ValueError("Log field 'extra_data' must be an object")

    for field in ("@timestamp", "timestamp"):
        value = event.get(field)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"Log field '{field}' must be an ISO 8601 string")
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as error:
                raise ValueError(
                    f"Log field '{field}' must be a valid ISO 8601 timestamp"
                ) from error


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
                _validate_event(event)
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
                _validate_event(event)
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
        if not reader.fieldnames or any(not name for name in reader.fieldnames):
            raise ValueError("CSV file must have a non-empty header")
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV file contains duplicate column names")

        for row in reader:
            if None in row:
                raise ValueError("CSV row contains more values than its header")
            if not any(value is not None and value.strip() for value in row.values()):
                continue
            event = {
                name: _parse_csv_value(name, value)
                for name, value in row.items()
                if value is not None
            }
            if "timestamp" in event and "@timestamp" not in event:
                event["@timestamp"] = event.pop("timestamp")
            _validate_event(event)
            yield event


def _iter_text_records(path):
    with path.open("r", encoding="utf-8-sig") as source:
        for line in source:
            message = line.strip()
            if message:
                yield {"message": message, "level": "INFO"}


def iter_log_records(path: Path, file_format: str):
    if file_format == "json":
        return _iter_json_records(path)
    if file_format == "csv":
        return _iter_csv_records(path)
    if file_format == "txt":
        return _iter_text_records(path)
    raise ValueError("Unsupported stored file format")
