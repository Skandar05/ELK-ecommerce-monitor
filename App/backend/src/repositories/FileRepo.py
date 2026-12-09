from bson import ObjectId
from bson.errors import InvalidId

from src.config import MongoDB
from src.models.Files import File


class FileRepository:
    @staticmethod
    def _collection():
        if MongoDB.db is None:
            raise RuntimeError("MongoDB is not connected")
        return MongoDB.db[File.COLLECTION]

    @staticmethod
    def _object_id(file_id):
        try:
            return ObjectId(file_id)
        except (InvalidId, TypeError):
            return None

    @staticmethod
    def create(file):
        collection = FileRepository._collection()
        result = collection.insert_one(file.to_document())
        file_id = result.inserted_id
        document = collection.find_one({"_id": file_id})
        return File.from_document(document)

    @staticmethod
    def find_all():
        return [
            File.from_document(document)
            for document in FileRepository._collection().find().sort("importDate", -1)
        ]

    @staticmethod
    def search_history(query, offset, size):
        collection = FileRepository._collection()
        total = collection.count_documents(query)
        documents = (
            collection.find(query)
            .sort("importDate", -1)
            .skip(offset)
            .limit(size)
        )
        return [File.from_document(document) for document in documents], total

    @staticmethod
    def find_by_id(file_id):
        object_id = FileRepository._object_id(file_id)
        if object_id is None:
            return None
        document = FileRepository._collection().find_one({"_id": object_id})
        return File.from_document(document) if document else None

    @staticmethod
    def update(file_id, data):
        object_id = FileRepository._object_id(file_id)
        if object_id is None:
            return None
        collection = FileRepository._collection()
        result = collection.update_one({"_id": object_id}, {"$set": data})
        if result.matched_count == 0:
            return None
        document = collection.find_one({"_id": object_id})
        return File.from_document(document) if document else None

    @staticmethod
    def delete(file_id):
        object_id = FileRepository._object_id(file_id)
        if object_id is None:
            return False
        result = FileRepository._collection().delete_one({"_id": object_id})
        return result.deleted_count == 1
