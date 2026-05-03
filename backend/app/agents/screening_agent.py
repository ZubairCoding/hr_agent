from app.agents.ai_service import AIService
from app.schemas.agent_results import ScreeningResult


SCREENING_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "score": {"type": "integer", "minimum": 1, "maximum": 10},
        "skills": {"type": "array", "items": {"type": "string"}},
        "experience_level": {
            "type": "string",
            "enum": ["intern", "junior", "mid", "senior", "lead", "executive", "unknown"],
        },
        "summary": {"type": "string"},
        "suggested_roles": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["score", "skills", "experience_level", "summary", "suggested_roles"],
}


class ScreeningAgent:
    def __init__(self, ai: AIService | None = None):
        self.ai = ai or AIService()

    async def analyze_cv(self, *, cv_text: str) -> ScreeningResult:
        system = (
            "You are the Screening Agent for an ATS. Analyze the CV text. "
            "Extract skills with evidence; score overall fit 1-10; infer experience level; suggest roles."
        )
        user = f"CV:\n{cv_text}\n\nReturn JSON only per schema."
        return await self.ai.generate_json_model(
            system=system,
            user=user,
            json_schema=SCREENING_SCHEMA,
            response_model=ScreeningResult,
        )
