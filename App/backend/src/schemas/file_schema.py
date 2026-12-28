from apiflask import Schema
from apiflask.fields import Boolean, File, Float, Integer, List, Nested, Raw, String
from marshmallow import validate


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


class FilePreviewResponseSchema(Schema):
    id = String(required=True)
    filename = String(required=True)
    format = String(required=True)
    total_logs = Integer(required=True)
    preview_count = Integer(required=True)
    has_more = Boolean(required=True)
    lines = List(
        Raw,
        required=True,
        metadata={"description": "First 10 parsed log records, or fewer if the file is shorter."},
    )


class FileHistoryQuerySchema(Schema):
    q = String(
        load_default="",
        metadata={"description": "Case-insensitive substring of the uploaded filename."},
    )
    format = String(validate=validate.OneOf(["csv", "json", "txt"]))
    status = String(
        validate=validate.OneOf(["waiting", "processing", "completed", "failed"]),
    )
    start = String(
        data_key="from",
        metadata={"description": "Inclusive importDate lower bound, ISO-8601."},
    )
    end = String(
        data_key="to",
        metadata={"description": "Inclusive importDate upper bound, ISO-8601."},
    )
    page = Integer(
        load_default=1,
        validate=validate.Range(min=1),
        metadata={"description": "1-based result page."},
    )
    size = Integer(
        load_default=25,
        validate=validate.Range(min=1, max=100),
        metadata={"description": "Page size (1-100)."},
    )


class FileHistoryResponseSchema(Schema):
    total = Integer(required=True)
    page = Integer(required=True)
    size = Integer(required=True)
    pages = Integer(required=True)
    results = List(Nested(FileMetadataSchema), required=True)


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
