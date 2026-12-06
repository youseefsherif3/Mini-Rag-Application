import logging
import os

import aiofiles
from fastapi import APIRouter, Depends, Request, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from controllers import DataController, ProcessController, ProjectController
from core.config import Settings, get_settings
from models import ResponseEnums
from models.AssetModel import AssetModel
from models.ChunkModel import ChunkModel
from models.db_schemas import Asset, DataChunk
from models.enums.AssetTypeEnums import AssetTypeEnums
from models.ProjectModel import ProjectModel

from .schemas.data import ProcessRequest

logger = logging.getLogger("uvicorn.error")

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"],
)


@data_router.post("/upload/{project_id}")
async def upload_data(request: Request, project_id: str, file: UploadFile, app_settings: Settings = Depends(get_settings)):

    if not ProjectController.is_valid_project_id(project_id):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "message": ResponseEnums.PROJECT_ID_INVALID.value,
            }
        )

    project_model = ProjectModel(db_client=request.app.db_client)

    project = await project_model.get_project_or_create_one(project_id=project_id)

    is_valid, message, status_code = DataController().validate_upload_file(file=file)

    if not is_valid:
        return JSONResponse(status_code=status_code, content=message)

    file_path, file_id = DataController().generate_unique_filepath(orig_file_name=file.filename, project_id=project_id)

    try:
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)

    except Exception as e:
        logger.error(f"Error occurred while uploading file: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "message": ResponseEnums.FILE_UPLOAD_FAILED.value,
            }
        )

    asset_model = AssetModel(db_client=request.app.db_client)

    asset_resource = Asset(
        asset_name=file_id,
        asset_project_id=project.id,
        asset_type=AssetTypeEnums.FILE.value,
        asset_size=os.path.getsize(file_path)
    )

    asset_record = await asset_model.create_asset(asset=asset_resource)

    return JSONResponse(
        content={
            "message": ResponseEnums.FILE_UPLOADED_SUCCESSFULLY.value,
            "file_id": str(asset_record.id),
        }
    )


@data_router.post("/process/{project_id}")
async def process_data(request: Request, project_id: str, process_request: ProcessRequest):

    if not ProjectController.is_valid_project_id(project_id):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "message": ResponseEnums.PROJECT_ID_INVALID.value,
            }
        )

    chunk_size = process_request.chunk_size
    chunk_overlap = process_request.overlap_size
    do_reset = process_request.do_reset

    project_model = ProjectModel(db_client=request.app.db_client)

    project = await project_model.get_project_or_create_one(project_id=project_id)

    asset_model = AssetModel(db_client=request.app.db_client)

    project_files_id = {}

    if process_request.file_id:
        asset_record = await asset_model.get_asset_record(asset_project_id=project.id, asset_name=process_request.file_id)

        if asset_record is None:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "message": ResponseEnums.FILE_NOT_FOUND.value,
                }
            )

        project_files_id = {
            asset_record.id: asset_record.asset_name
        }

    else:
        project_files = await asset_model.get_all_project_assets(project_id=project.id, asset_type=AssetTypeEnums.FILE.value)

        project_files_id = {
            record.id: record.asset_name
            for record in project_files
        }

    if len(project_files_id) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "message": ResponseEnums.NO_FILES_FOUND_FOR_PROCESSING.value,
            }
        )

    process_controller = ProcessController(project_id=project_id)

    # Build every file's chunks first, so nothing is deleted or stored
    # unless all selected files were processed successfully.
    processed_files = []

    for asset_id, file_id in project_files_id.items():

        file_content = await run_in_threadpool(process_controller.get_file_content, file_id=file_id)

        if file_content is None:
            logger.error(f"Error occurred while processing file: {file_id}. File content could not be loaded.")
            continue

        file_chunks = await run_in_threadpool(
            process_controller.process_file_content,
            file_content=file_content,
            file_id=file_id,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "message": ResponseEnums.FILE_PROCESSING_FAILED.value,
                }
            )

        file_chunks_records = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i + 1,
                chunk_project_id=project.id,
                chunk_asset_id=asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]

        processed_files.append((asset_id, file_id, file_chunks_records))

    if len(processed_files) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "message": ResponseEnums.FILE_PROCESSING_FAILED.value,
            }
        )

    chunk_model = ChunkModel(db_client=request.app.db_client)

    if do_reset == 1:
        await chunk_model.delete_chunks_by_project_id(project_id=project.id)
    else:
        # Re-processing a file replaces its previous chunks instead of duplicating them.
        await chunk_model.delete_chunks_by_asset_ids(asset_ids=[asset_id for asset_id, _, _ in processed_files])

    no_records = 0

    for _, _, file_chunks_records in processed_files:
        no_records += await chunk_model.insert_many_chunks(chunks=file_chunks_records)

    return JSONResponse(
        content={
            "message": ResponseEnums.FILE_PROCESSED_SUCCESSFULLY.value,
            "file_id": processed_files[-1][1],
            "total_chunks": no_records,
            "total_files": len(processed_files)
        }
    )
