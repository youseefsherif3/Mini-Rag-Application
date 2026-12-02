from fastapi import FastAPI, APIRouter, Depends, UploadFile, status, Request
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController, ProcessController
import aiofiles
from models import ResponseEnums
import os
import logging
from .schemas.data import ProcessRequest
from models.ProjectModel import ProjectModel

logger = logging.getLogger("uvicorn.error")

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1","data"],
)

@data_router.post("/upload/{project_id}")
async def uplaod_data(request:Request, project_id:str, file:UploadFile, app_settings:Settings = Depends(get_settings)):
    
    project_model = ProjectModel(db_client=request.app.db_client)
    
    project = await project_model.get_project_or_create_one(project_id=project_id)
    
    is_valid, message = DataController().validate_upload_file(file=file)

    if not is_valid:
        return JSONResponse(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, content=message)

    project_dir_path = ProjectController().get_project_path(project_id=project_id)
    
    file_path, file_id = DataController().generate_unique_filepath(orig_file_name=file.filename, project_id=project_id)

    try: 
        async with aiofiles.open(file_path, "wb") as f : 
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
                
    except Exception as e:
        logger.error(f"Error occurred while uploading file: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "message" : ResponseEnums.FILE_UPLOAD_FAILED.value,
            }
        )

    return JSONResponse(
        content={
            "message" : ResponseEnums.FILE_UPLOADED_SUCCESS.value,
            "file_id" : file_id,
        }
    )


@data_router.post("/process/{project_id}")
async def process_data(project_id:str, request:ProcessRequest):
    file_id = request.file_id
    chunk_size = request.chunk_size
    chunk_overlap = request.overlap_size
    
    process_controller = ProcessController(project_id=project_id)
    
    file_content = process_controller.get_file_content(file_id=file_id)
    
    file_chunks = process_controller.process_file_content(
        file_content=file_content,
        file_id=file_id,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    
    if file_chunks is None or len(file_chunks) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "message" : ResponseEnums.FILE_PROCESSING_FAILED.value,
            }
        )
        
    return file_chunks
    
    