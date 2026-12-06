import mimetypes
import os
import re

from fastapi import UploadFile

from models import ProcessingEnums, ResponseEnums

from .BaseController import BaseController
from .ProjectController import ProjectController


class DataController(BaseController):

    def __init__(self):
        super().__init__()
        self.size_scale = 1048576 # 1MB

    def get_file_size(self, file: UploadFile):
        if file.size is not None:
            return file.size

        file.file.seek(0, os.SEEK_END)
        size = file.file.tell()
        file.file.seek(0)
        return size

    def validate_upload_file(self, file: UploadFile):
        """Return (is_valid, response_content, http_status_code)."""
        file_extension = os.path.splitext(file.filename or "")[-1].lstrip(".").lower()
        allowed_extensions = {extension.value for extension in ProcessingEnums}

        # The content type must be allowed, the extension must be supported,
        # and both must describe the same kind of file (for example .pdf with application/pdf).
        expected_content_type, _ = mimetypes.guess_type(file.filename or "")

        if (
            file.content_type not in self.app_settings.FILE_ALLOWED_EXTENSIONS
            or file_extension not in allowed_extensions
            or file.content_type != expected_content_type
        ):
            return False, {"message": ResponseEnums.FILE_TYPE_NOT_ALLOWED.value}, 415

        if self.get_file_size(file) > self.app_settings.FILE_MAX_SIZE * self.size_scale:
            return False, {"message": ResponseEnums.FILE_SIZE_TOO_LARGE.value}, 413

        return True, {"message": ResponseEnums.FILE_VALIDATED_SUCCESSFULLY.value}, 200

    def generate_unique_filepath(self, orig_file_name: str, project_id: str):
        random_filename = self.generate_random_string()

        project_path = ProjectController().get_project_path(project_id=project_id)

        cleaned_file_name = self.get_clean_filename(orig_file_name=orig_file_name)

        new_file_path = os.path.join(
            project_path,
            random_filename + "_" + cleaned_file_name
        )

        while os.path.exists(new_file_path):
            random_filename = self.generate_random_string()

            new_file_path = os.path.join(
                project_path,
                random_filename + "_" + cleaned_file_name
            )

        return new_file_path, random_filename + "_" + cleaned_file_name

    def get_clean_filename(self, orig_file_name: str):
        file_stem, file_extension = os.path.splitext(orig_file_name.strip())
        cleaned_file_name = re.sub(r'[^\w]', '', file_stem)
        cleaned_extension = re.sub(r'[^a-zA-Z0-9.]', '', file_extension).lower()

        return cleaned_file_name + cleaned_extension
