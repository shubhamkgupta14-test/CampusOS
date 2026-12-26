from redis.asyncio import Redis

from app.core.config import get_settings

redis_client = Redis.from_url(get_settings().redis_url, decode_responses=True)


async def clear_school_cache(school_id: str) -> None:
    async for key in redis_client.scan_iter(match=f"school:{school_id}:*"):
        await redis_client.delete(key)
