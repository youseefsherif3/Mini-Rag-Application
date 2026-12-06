import os

from .BaseController import BaseController


class ProjectController(BaseController):
    def __init__(self):
        super().__init__()

    @staticmethod
    def is_valid_project_id(project_id: str):
        return project_id.isalnum()

    def get_project_path(self, project_id: str):
        if not self.is_valid_project_id(project_id):
            raise ValueError("project_id must be alphanumeric")

        project_dir = os.path.join(self.files_path, project_id)

        if not os.path.exists(project_dir):
            os.makedirs(project_dir)

        return project_dir
