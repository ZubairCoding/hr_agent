import json

from fastapi import BackgroundTasks
from redis.asyncio import Redis

from app.agents.screening_agent import ScreeningAgent
from app.db.redis import get_redis
from app.db.session import SessionLocal
from app.services.analysis import upsert_candidate_analysis
from app.services.candidates import get_candidate

CV_QUEUE_KEY = "hr_agent:cv_queue"


def enqueue_cv_analysis(background: BackgroundTasks, *, candidate_id: int) -> None:
    """
    Enqueue work into Redis so it can be processed by a separate worker.
    In the request path, we only push a job into Redis.
    """

    async def _push():
        redis = await get_redis()
        await redis.lpush(CV_QUEUE_KEY, json.dumps({"candidate_id": candidate_id}))

    background.add_task(_push)


async def process_one_cv_job(redis: Redis) -> bool:
    """
    Worker entrypoint: pops a single CV job and processes it.
    Returns True if a job was processed.
    """
    raw = await redis.rpop(CV_QUEUE_KEY)
    if not raw:
        return False

    payload = json.loads(raw)
    candidate_id = int(payload["candidate_id"])

    async with SessionLocal() as db:
        candidate = await get_candidate(db, candidate_id)
        if not candidate or not candidate.cv_text:
            return True

        agent = ScreeningAgent()
        result = await agent.analyze_cv(cv_text=candidate.cv_text)

        await upsert_candidate_analysis(
            db,
            candidate_id=candidate.id,
            skills=result.skills,
            score_1_to_10=int(result.score),
            experience_level=str(result.experience_level or "unknown"),
            suggested_roles=result.suggested_roles,
            summary=result.summary,
            raw=result.model_dump(),
        )

        # Cache for quick reads (10 minutes)
        cache_key = f"hr_agent:analysis:{candidate.id}"
        await redis.setex(cache_key, 600, json.dumps(result.model_dump()))

    return True
 
