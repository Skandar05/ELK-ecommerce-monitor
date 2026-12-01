from src.config import MongoDB, elasticsearch, redis


def health_check():
    try:
        if MongoDB.mongo_client is None:
            raise RuntimeError("MongoDB is not connected")
        MongoDB.mongo_client.admin.command("ping")

        if elasticsearch.elasticsearch_client is None:
            raise RuntimeError("Elasticsearch is not connected")
        if not elasticsearch.elasticsearch_client.ping():
            raise RuntimeError("Elasticsearch ping was unsuccessful")

        if redis.redis_client is None:
            raise RuntimeError("Redis is not connected")
        if not redis.redis_client.ping():
            raise RuntimeError("Redis ping was unsuccessful")

        return {
            "mongo": "healthy",
            "elasticsearch": "healthy",
            "redis": "healthy",
        }, 200
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}, 500