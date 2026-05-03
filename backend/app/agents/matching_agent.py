from app.agents.ai_service import AIService
from app.schemas.agent_results import MatchResult


MATCH_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "match_score": {"type": "integer", "minimum": 1, "maximum": 100},
        "fits": {"type": "boolean"},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "explanation": {"type": "string"},
    },
    "required": ["match_score", "fits", "strengths", "gaps", "explanation"],
}


class MatchingAgent:
    def __init__(self, ai: AIService | None = None):
        self.ai = ai or AIService()

    async def match(
        self,
        *,
        candidate_cv: str,
        job_requirements: str,
        screening_summary: str | None = None,
    ) -> MatchResult:
        system = (
            "You are the Matching Agent. Compare candidate CV to job requirements. "
            "Return structured JSON: score 1-100, whether they fit, strengths, gaps, concise explanation."
        )
        extra = f"\nScreening context: {screening_summary}\n" if screening_summary else ""
        user = (
            f"{extra}"
            f"JOB REQUIREMENTS:\n{job_requirements}\n\n"
            f"CANDIDATE CV:\n{candidate_cv}\n"
        )
        return await self.ai.generate_json_model(
            system=system,
            user=user,
            json_schema=MATCH_SCHEMA,
            response_model=MatchResult,
        )
