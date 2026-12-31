from apiflask import APIBlueprint
from src.security_decorators import auth_required, roles_accepted, roles_required

from src.controllers.file_controller import (
    delete_file as delete_file_controller,
    get_file as get_file_controller,
    get_files as get_files_controller,
    preview_file as preview_file_controller,
    search_file_history as search_file_history_controller,
    update_file as update_file_controller,
    upload_file as upload_file_controller,
)
from src.controllers.log_stream_controller import (
    stream_file_to_logstash as stream_file_controller,
)
from src.schemas.file_schema import (
    CreateFileResponseSchema,
    FileHistoryQuerySchema,
    FileHistoryResponseSchema,
    FileMetadataSchema,
    FilePreviewResponseSchema,
    FileStatusUpdateSchema,
    FileUploadSchema,
    MessageSchema,
    StreamFileResponseSchema,
    UpdateFileResponseSchema,
)


file_bp = APIBlueprint(
    "files",
    __name__,
    url_prefix="/api/v1/files",
    tag="Files",
)


@file_bp.post("/")
@file_bp.input(FileUploadSchema, location="files")
@file_bp.output(CreateFileResponseSchema, status_code=201)
@file_bp.doc(responses={
    400: "Invalid upload or file content",
    413: "File exceeds the upload size limit",
    422: "Missing or invalid multipart upload",
    500: "Upload could not be completed",
})
@auth_required()
@roles_accepted("admin", "analyste")
def create_file(files_data):
    return upload_file_controller(files_data["file"])


@file_bp.get("/")
@file_bp.output(FileMetadataSchema(many=True), schema_name="FileListResponse")
@file_bp.doc(responses={500: "Files could not be listed"})
@auth_required()
@roles_accepted("admin", "analyste")
def get_files():
    return get_files_controller()


@file_bp.get("/history")
@file_bp.input(FileHistoryQuerySchema, location="query")
@file_bp.output(FileHistoryResponseSchema)
@file_bp.doc(responses={
    400: "Invalid date range or pagination window",
    422: "Invalid file history search parameters",
    500: "File import history could not be searched",
})
@auth_required()
@roles_accepted("admin", "analyste")
def search_file_history(query_data):
    return search_file_history_controller(query_data)


@file_bp.get("/<file_id>")
@file_bp.output(FileMetadataSchema, schema_name="FileDetailResponse")
@file_bp.doc(responses={404: "File not found", 500: "File could not be retrieved"})
@auth_required()
@roles_accepted("admin", "analyste")
def get_file(file_id):
    return get_file_controller(file_id)


@file_bp.get("/<file_id>/preview")
@file_bp.output(FilePreviewResponseSchema)
@file_bp.doc(responses={
    404: "File or stored upload content not found",
    500: "File preview could not be generated",
})
@auth_required()
@roles_accepted("admin", "analyste")
def preview_file(file_id):
    return preview_file_controller(file_id)


@file_bp.patch("/<file_id>")
@file_bp.input(FileStatusUpdateSchema)
@file_bp.output(UpdateFileResponseSchema)
@file_bp.doc(responses={
    400: "Invalid status update",
    404: "File not found",
    500: "File could not be updated",
})
@auth_required()
@roles_accepted("admin", "analyste")
def patch_file(file_id, json_data):
    return update_file_controller(file_id, json_data)


@file_bp.put("/<file_id>")
@file_bp.input(FileStatusUpdateSchema)
@file_bp.output(UpdateFileResponseSchema)
@file_bp.doc(responses={
    400: "Invalid status update",
    404: "File not found",
    500: "File could not be updated",
})
@auth_required()
@roles_accepted("admin", "analyste")
def put_file(file_id, json_data):
    return update_file_controller(file_id, json_data)



@file_bp.delete("/<file_id>")
@file_bp.output(MessageSchema)
@file_bp.doc(responses={404: "File not found", 500: "File could not be deleted"})
@auth_required()
@roles_accepted("admin", "analyste")
def delete_file(file_id):
    return delete_file_controller(file_id)


@file_bp.post("/<file_id>/stream")
@file_bp.output(StreamFileResponseSchema)
@file_bp.doc(responses={
    400: "The stored file contains invalid or empty log data",
    404: "File not found",
    500: "File streaming could not be started",
    502: "Logstash could not receive the log records",
})
@auth_required()
@roles_accepted("admin", "analyste")
def stream_file(file_id):
    return stream_file_controller(file_id)
