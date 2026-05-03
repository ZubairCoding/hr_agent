import asyncio

from app.db.redis import get_redis
from app.services.cv_processing import process_one_cv_job


async def main() -> None:
    redis = await get_redis()
    while True:
        processed = await process_one_cv_job(redis)
        if not processed:
            await asyncio.sleep(1.0)


if __name__ == "__main__":
    asyncio.run(main())
 
