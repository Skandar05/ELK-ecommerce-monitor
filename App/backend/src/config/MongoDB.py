
import os
from pymongo import MongoClient
from pymongo.errors import PyMongoError

mongo_client = None
db = None


def connect_mongodb():
    global mongo_client, db

    mongo_url = os.getenv("MONGO_URI") or os.getenv("MONGO_URL")

    if not mongo_url:
        raise RuntimeError(
            "MongoDB connection failed: "
            "MONGO_URI or MONGO_URL is not configured"
        )

    try:
        mongo_client = MongoClient(
            mongo_url,
            username=os.getenv("MONGO_USERNAME") or None,
            password=os.getenv("MONGO_PASSWORD") or None,
            authSource=os.getenv("MONGO_AUTH_SOURCE", "admin"),
            serverSelectionTimeoutMS=5000,
        )

        # Vérifier réellement la connexion
        mongo_client.admin.command("ping")

        # Sélectionner la base de données
        db_name = os.getenv("MONGO_DATABASE") or os.getenv("MONGO_DB_NAME")

        if db_name:
            db = mongo_client[db_name]
        else:
            db = mongo_client.get_default_database()

        print("MongoDB connected")

        return db

    except PyMongoError as error:
        if mongo_client:
            mongo_client.close()
            mongo_client = None

        raise RuntimeError(
            f"MongoDB connection failed: {error}"
        ) from error


def close_mongodb():
    global mongo_client, db

    if mongo_client:
        mongo_client.close()
        mongo_client = None
        db = None
        print("MongoDB connection closed")
