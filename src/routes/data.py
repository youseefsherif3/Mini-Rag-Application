from fastapi import FastAPI, APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController
import aiofiles
from models import ResponseEnums
import os
import logging

logger = logging.getLogger("uvicorn.error")

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1","data"],
)

@data_router.post("/upload/{project_id}")
async def uplaod_data(project_id:str, file:UploadFile, app_settings:Settings = Depends(get_settings)):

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
