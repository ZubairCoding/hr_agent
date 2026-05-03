from app.agents.ai_service import AIService
from app.schemas.agent_results import InterviewResult


INTERVIEW_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "behavioral": {"type": "array", "items": {"type": "string"}},
        "technical": {"type": "array", "items": {"type": "string"}},
        "notes_for_interviewer": {"type": "string"},
    },
    "required": ["behavioral", "technical", "notes_for_interviewer"],
}


class InterviewAgent:
    def __init__(self, ai: AIService | None = None):
        self.ai = ai or AIService()

    async def generate_questions(
        self,
        *,
        role_title: str,
        job_requirements: str | None = None,
        candidate_highlights: str | None = None,
    ) -> InterviewResult:
        system = (
            "You are the Interview Agent. Generate interview questions tailored to the role. "
            "Include both behavioral and technical questions. Be specific and fair."
        )
        user = f"Role: {role_title}\n"
        if job_requirements:
            user += f"Requirements:\n{job_requirements}\n"
        if candidate_highlights:
            user += f"Candidate highlights:\n{candidate_highlights}\n"
        user += "Return JSON per schema."
        return await self.ai.generate_json_model(
            system=system,
            user=user,
            json_schema=INTERVIEW_SCHEMA,
            response_model=InterviewResult,
        )
