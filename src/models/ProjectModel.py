from .BaseDataModel import BaseDataModel
from .db_schemas import Project
from .enums.DataBaseEnums import DataBaseEnums


class ProjectModel(BaseDataModel):
    collection_name = DataBaseEnums.COLLECTION_PROJECT_NAME.value
    db_schema = Project

    async def create_project(self, project: Project):
        result = await self.collection.insert_one(project.model_dump(by_alias=True, exclude_unset=True))
        return result.inserted_id

    async def get_project_or_create_one(self, project_id: str):
        record = await self.collection.find_one({"project_id": project_id})
        if record is None:
            project = Project(project_id=project_id)
            inserted_id = await self.create_project(project=project)
            return Project(_id=inserted_id, project_id=project_id)

        return Project(**record)

    async def get_all_projects(self, page: int = 1, page_size: int = 10):
        total_documents = await self.collection.count_documents({})

        total_pages = total_documents // page_size
        if total_documents % page_size > 0:
            total_pages += 1

        cursor = self.collection.find().skip((page - 1) * page_size).limit(page_size)
        projects = []
        async for document in cursor:
            projects.append(Project(**document))

        return projects, total_pages
