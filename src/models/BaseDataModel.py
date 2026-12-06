from core.config import get_settings


class BaseDataModel:
    """Base class for MongoDB models.

    Subclasses set `collection_name` and `db_schema` (a schema exposing `get_indexes()`).
    """

    collection_name: str = None
    db_schema = None

    def __init__(self, db_client: object):
        self.db_client = db_client
        self.app_settings = get_settings()
        self.collection = self.db_client[self.collection_name]

    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        await instance.init_collection()
        return instance

    async def init_collection(self):
        for index in self.db_schema.get_indexes():
            await self.collection.create_index(index["key"], name=index["name"], unique=index["unique"])
