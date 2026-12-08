from apiflask import Schema
from apiflask.fields import File, Float, Integer, Nested, String


class FileUploadSchema(Schema):
    file = File(
        required=True,
        metadata={
            "description": "JSON, CSV, or TXT upload; maximum file size is 100 MB."
        },
    )


class FileMetadataSchema(Schema):
    id = String(required=True)
    filename = String(required=True)
    format = String(required=True)
    importDate = String(required=True, metadata={"format": "date-time"})
    taille = Float(
        required=True,
        metadata={"description": "Uploaded file size in bytes."},
    )
    NbLog = Integer(
        required=True,
        metadata={"description": "Number of JSON records, CSV data rows, or nonblank TXT lines."},
    )
    status = String(required=True)


class CreateFileMetadataSchema(FileMetadataSchema):
    pass


class UpdateFileMetadataSchema(FileMetadataSchema):
    pass


class CreateFileResponseSchema(Schema):
    message = String(required=True)
    id = String(required=True)
    file = Nested(CreateFileMetadataSchema, required=True)


class UpdateFileResponseSchema(Schema):
    message = String(required=True)
    file = Nested(UpdateFileMetadataSchema, required=True)


class FileStatusUpdateSchema(Schema):
    status = String(
        required=True,
        metadata={"description": "Current ingestion state: waiting, processing, completed, or failed."},
    )


class MessageSchema(Schema):
    message = String(required=True)


class StreamFileResponseSchema(Schema):
    message = String(required=True)
    streamed = Integer(required=True)


class HealthSchema(Schema):
    mongo = String(required=True)
    elasticsearch = String(required=True)
    redis = String(required=True)
