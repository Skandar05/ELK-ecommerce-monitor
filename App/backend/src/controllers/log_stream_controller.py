import json
import logging
import os
from pathlib import Path
import socket

from flask import current_app, jsonify

from src.services.FileService import FileService
from src.services.log_file_parser import iter_log_records

logger = logging.getLogger(__name__)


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
        try:
            timeout = float(os.getenv("LOGSTASH_TIMEOUT", "600"))
            if timeout <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return _error_response("Logstash timeout is not configured correctly", 500)
        with socket.create_connection((host, port), timeout=timeout) as connection:
            for event in iter_log_records(stored_path, file_record.format):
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
