import os

from redis import Redis
from redis.exceptions import RedisError

redis_client = None


def connect_redis():
    global redis_client

    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        client = Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
    else:
        host = os.getenv("REDIS_HOST")
        if not host:
            raise RuntimeError(
                "Redis connection failed: REDIS_URL or REDIS_HOST is not configured"
            )

        try:
            port = int(os.getenv("REDIS_PORT", "6379"))
        except ValueError as error:
            raise RuntimeError(
                "Redis connection failed: REDIS_PORT must be an integer"
            ) from error

        client = Redis(
            host=host,
            port=port,
            password=os.getenv("REDIS_PASSWORD") or None,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )

    try:
        if not client.ping():
            client.close()
            raise RuntimeError("Redis connection failed: ping was unsuccessful")
    except RedisError as error:
        client.close()
        raise RuntimeError(f"Redis connection failed: {error}") from error

    redis_client = client
    return client


def close_redis():
    global redis_client

    if redis_client:
        redis_client.close()
        redis_client = None