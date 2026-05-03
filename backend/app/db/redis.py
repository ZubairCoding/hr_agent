from redis.asyncio import Redis

from app.core.settings import settings

redis_client: Redis | None = None


async def get_redis() -> Redis:
    # Lazily init so import-time doesn't fail in tests.
    global redis_client
    if redis_client is None:
        redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return redis_client
 
