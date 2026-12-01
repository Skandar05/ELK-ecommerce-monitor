from src.config.elasticsearch import connect_elasticsearch
from src.config.MongoDB import connect_mongodb
from src.config.redis import connect_redis


def health_check():
    try:
        # Check MongoDB connection
        if connect_mongodb() is None:
            raise RuntimeError("MongoDB connection failed")
            # Check Elasticsearch connection
        elif connect_elasticsearch() is None:
            raise RuntimeError("Elasticsearch connection failed")

            # Check Redis connection
        elif connect_redis() is None:
            raise RuntimeError("Redis connection failed")

        else: 

        # Check Elasticsearch connection
            return {"mongo": "healthy", "elasticsearch": "healthy", "redis": "healthy"}, 200

    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}, 500