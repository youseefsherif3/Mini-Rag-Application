from bson import ObjectId

from .BaseDataModel import BaseDataModel
from .db_schemas import Asset
from .enums.DataBaseEnums import DataBaseEnums


class AssetModel(BaseDataModel):
    collection_name = DataBaseEnums.COLLECTION_ASSET_NAME.value
    db_schema = Asset

    async def create_asset(self, asset: Asset):
        result = await self.collection.insert_one(asset.model_dump(by_alias=True, exclude_none=True))
        asset.id = result.inserted_id
        return asset

    async def get_all_project_assets(self, project_id: str, asset_type: str):
        result = await self.collection.find({
            "asset_project_id": ObjectId(project_id) if isinstance(project_id, str) else project_id,
            "asset_type": asset_type
        }).to_list(length=None)

        return [
            Asset(**record)
            for record in result
        ]

    async def get_asset_record(self, asset_project_id: str, asset_name: str):

        result = await self.collection.find_one({
            "asset_project_id": ObjectId(asset_project_id) if isinstance(asset_project_id, str) else asset_project_id,
            "asset_name": asset_name
        })

        if result:
            return Asset(**result)

        return None
