from apiflask import APIBlueprint

from src.controllers.file_controller import (
    delete_file as delete_file_controller,
    get_file as get_file_controller,
    get_files as get_files_controller,
    update_file as update_file_controller,
    upload_file as upload_file_controller,
)
from src.schemas.file_schema import (
    CreateFileResponseSchema,
    FileMetadataSchema,
    FileStatusUpdateSchema,
    FileUploadSchema,
    MessageSchema,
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
def create_file(files_data):
    return upload_file_controller(files_data["file"])


@file_bp.get("/")
@file_bp.output(FileMetadataSchema(many=True), schema_name="FileListResponse")
@file_bp.doc(responses={500: "Files could not be listed"})
def get_files():
    return get_files_controller()


@file_bp.get("/<file_id>")
@file_bp.output(FileMetadataSchema, schema_name="FileDetailResponse")
@file_bp.doc(responses={404: "File not found", 500: "File could not be retrieved"})
def get_file(file_id):
    return get_file_controller(file_id)


@file_bp.patch("/<file_id>")
@file_bp.put("/<file_id>")
@file_bp.input(FileStatusUpdateSchema, location="json")
@file_bp.output(UpdateFileResponseSchema)
@file_bp.doc(responses={
    400: "Invalid status update",
    404: "File not found",
    422: "Missing or invalid status",
    500: "File status could not be updated",
})
def update_file(file_id, json_data):
    return update_file_controller(file_id, json_data)


@file_bp.delete("/<file_id>")
@file_bp.output(MessageSchema)
@file_bp.doc(responses={404: "File not found", 500: "File could not be deleted"})
def delete_file(file_id):
    return delete_file_controller(file_id)


@file_bp.post("/Add")
@file_bp.input(
    FileUploadSchema,
    location="files",
    schema_name="LegacyFileUploadSchema",
)
@file_bp.output(
    CreateFileResponseSchema,
    status_code=201,
    schema_name="LegacyCreateFileResponseSchema",
)
@file_bp.doc(responses={
    400: "Invalid upload or file content",
    413: "File exceeds the upload size limit",
    422: "Missing or invalid multipart upload",
    500: "Upload could not be completed",
})
def legacy_upload_file(files_data):
    return upload_file_controller(files_data["file"])


@file_bp.get("/GetAll")
@file_bp.output(FileMetadataSchema(many=True), schema_name="LegacyFileListResponse")
@file_bp.doc(responses={500: "Files could not be listed"})
def legacy_get_files():
    return get_files_controller()


@file_bp.get("/get/<file_id>")
@file_bp.output(FileMetadataSchema, schema_name="LegacyFileDetailResponse")
@file_bp.doc(responses={404: "File not found", 500: "File could not be retrieved"})
def legacy_get_file(file_id):
    return get_file_controller(file_id)


@file_bp.delete("/delete/<file_id>")
@file_bp.output(MessageSchema, schema_name="LegacyDeleteFileResponse")
@file_bp.doc(responses={404: "File not found", 500: "File could not be deleted"})
def legacy_delete_file(file_id):
    return delete_file_controller(file_id)
