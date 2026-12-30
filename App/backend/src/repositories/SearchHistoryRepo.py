from bson import ObjectId
from bson.errors import InvalidId

from src.config import MongoDB
from src.models.SearchHistory import SearchHistory


class SearchHistoryRepository:
    @staticmethod
    def _collection():
        if MongoDB.db is None:
            raise RuntimeError("MongoDB is not connected")
        return MongoDB.db[SearchHistory.COLLECTION]

    @staticmethod
    def create(search):
        collection = SearchHistoryRepository._collection()
        result = collection.insert_one(search.to_document())
        document = collection.find_one({"_id": result.inserted_id})
        return SearchHistory.from_document(document)

    @staticmethod
    def update(search_id, search):
        try:
            object_id = ObjectId(search_id)
        except (InvalidId, TypeError):
            return None
        collection = SearchHistoryRepository._collection()
        result = collection.update_one(
            {"_id": object_id},
            {"$set": search.to_document()},
        )
        if result.matched_count == 0:
            return None
        document = collection.find_one({"_id": object_id})
        return SearchHistory.from_document(document)

    @staticmethod
    def search(query, offset, size):
        collection = SearchHistoryRepository._collection()
        total = collection.count_documents(query)
        documents = (
            collection.find(query)
            .sort("performed_at", -1)
            .skip(offset)
            .limit(size)
        )
        return [SearchHistory.from_document(document) for document in documents], total

    @staticmethod
    def delete(search_id):
        try:
            object_id = ObjectId(search_id)
        except (InvalidId, TypeError):
            return False
        result = SearchHistoryRepository._collection().delete_one({"_id": object_id})
        return result.deleted_count == 1
