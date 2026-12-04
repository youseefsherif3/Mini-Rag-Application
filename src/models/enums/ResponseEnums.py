from enum import Enum

class ResponseEnums(Enum):
    FILE_VALIDATED_SUCCESSFULLY = "File validated successfully"
    FILE_TYPE_NOT_ALLOWED = "File type is not allowed."
    FILE_SIZE_TOO_LARGE = "File size is too large."
    FILE_UPLOADED_SUCCESSFULLY = "File uploaded successfully"
    FILE_UPLOAD_FAILED = "File upload failed"
    FILE_VALIDATION_FAILED = "File validation failed"
    FILE_UPLOADED_SUCCESS = "File Uploaded Success"
    FILE_PROCESSING_FAILED = "File processing failed"
    FILE_PROCESSED_SUCCESSFULLY = "File processed successfully"
    NO_FILES_FOUND_FOR_PROCESSING = "No files found for processing"
    FILE_NOT_FOUND = "File not found"

    