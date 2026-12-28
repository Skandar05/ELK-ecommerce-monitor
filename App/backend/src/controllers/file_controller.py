import logging

from flask import current_app, jsonify

from src.services.FileService import (
    FileService,
    FileTooLargeError,
    StoredFileContentError,
)


logger = logging.getLogger(__name__)


def _error_response(message, status):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def upload_file(file_storage):
    try:
        if file_storage is None:
            return _error_response("A file upload is required", 400)
        file = FileService.upload_file(
            file_storage.stream,
            file_storage.filename,
            current_app.config["UPLOAD_FOLDER"],
        )
        return {
            "message": "File uploaded successfully; waiting for Logstash and Elasticsearch",
            "id": str(file.id),
            "file": file.to_dict(),
        }, 201
    except FileTooLargeError as error:
        return _error_response(str(error), 413)
    except ValueError as error:
        return _error_response(str(error), 400)
    except Exception:
        logger.exception("Failed to upload file")
        return _error_response("Failed to upload file", 500)


def get_files():
    try:
        files = FileService.get_files()
        return [file.to_dict() for file in files], 200
    except Exception:
        logger.exception("Failed to list files")
        return _error_response("Failed to list files", 500)


def search_file_history(parameters):
    try:
        return FileService.search_history(parameters), 200
    except ValueError as error:
        return _error_response(str(error), 400)
    except Exception:
        logger.exception("Failed to search file import history")
        return _error_response("Failed to search file import history", 500)


def get_file(file_id):
    try:
        file = FileService.get_file(file_id)
        return file.to_dict(), 200
    except ValueError as error:
        return _error_response(str(error), 404)
    except Exception:
        logger.exception("Failed to retrieve file")
        return _error_response("Failed to retrieve file", 500)


def preview_file(file_id):
    try:
        return FileService.preview_file(
            file_id,
            current_app.config["UPLOAD_FOLDER"],
        ), 200
    except ValueError as error:
        return _error_response(str(error), 404)
    except FileNotFoundError as error:
        return _error_response(str(error), 404)
    except StoredFileContentError as error:
        logger.exception("Failed to parse stored file %s for preview", file_id)
        return _error_response(str(error), 500)
    except Exception:
        logger.exception("Failed to preview file %s", file_id)
        return _error_response("Failed to preview file", 500)


def update_file(file_id, data):
    try:
        file = FileService.update_file(file_id, data)
        return {
            "message": "File updated successfully",
            "file": file.to_dict(),
        }, 200
    except ValueError as error:
        status = 404 if str(error) == "File not found" else 400
        return _error_response(str(error), status)
    except Exception:
        logger.exception("Failed to update file")
        return _error_response("Failed to update file", 500)


def delete_file(file_id):
    try:
        FileService.delete_file(file_id, current_app.config["UPLOAD_FOLDER"])
        return {"message": "File deleted successfully"}, 200
    except ValueError as error:
        return _error_response(str(error), 404)
    except Exception:
        logger.exception("Failed to delete file")
        return _error_response("Failed to delete file", 500)
