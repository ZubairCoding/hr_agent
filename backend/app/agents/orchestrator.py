"""
Central orchestrator: classifies user intent, may invoke multiple agents, merges outputs.
Uses tool_* helpers to load candidates/jobs when IDs are present.
"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from redis.asyncio import Redis

from app.agents.interview_agent import InterviewAgent
from app.agents.matching_agent import MatchingAgent
from app.agents.screening_agent import ScreeningAgent
from app.agents.tools import ToolContext, tool_get_candidate, tool_get_job
from app.agents.ai_service import AIService
from app.schemas.agent_results import MatchResult, OrchestratorPlan, ScreeningResult
from app.services.rag_service import rag_answer


CLASSIFIER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "pipeline": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["screening", "matching", "interview", "hr_chat", "rag"],
            },
        },
        "candidate_id": {"type": ["integer", "null"]},
        "job_id": {"type": ["integer", "null"]},
        "role_title": {"type": ["string", "null"]},
        "freeform_cv_text": {"type": ["string", "null"]},
        "rag_doc_type": {"type": ["string", "null"]},
    },
    "required": [
        "pipeline",
        "candidate_id",
        "job_id",
        "role_title",
        "freeform_cv_text",
        "rag_doc_type",
    ],
}


class Orchestrator:
    def __init__(
        self,
        db: AsyncSession,
        redis: Redis,
        ai: AIService | None = None,
    ):
        self.db = db
        self.redis = redis
        self.ai = ai or AIService()
        self.ctx = ToolContext(db=db)
        self.screening = ScreeningAgent(self.ai)
        self.matching = MatchingAgent(self.ai)
        self.interview = InterviewAgent(self.ai)

    async def classify(
        self, *, user_message: str, candidate_id: int | None, job_id: int | None
    ) -> OrchestratorPlan:
        system = (
            "You route HR requests to agent pipelines. Choose an ordered list `pipeline` from: "
            "screening, matching, interview, hr_chat. "
            "If user wants CV analysis → include screening. "
            "If match/compare candidate to job → include matching (often after screening if CV provided). "
            "If interview questions → include interview. "
            "General HR Q&A / policy → hr_chat (uses internal knowledge base via RAG). "
            "If user asks to search only internal docs / knowledge base / handbook → include rag; "
            "set rag_doc_type to a filter like hr_policy, handbook, job_description when implied, else null. "
            "You may include multiple steps, e.g. [screening, matching]. "
            "Extract candidate_id/job_id from the message if present; else use provided hints."
        )
        user = (
            f"user_message: {user_message}\n"
            f"hint_candidate_id: {candidate_id}\n"
            f"hint_job_id: {job_id}\n"
        )
        data = await self.ai.generate_json_model(
            system=system,
            user=user,
            json_schema=CLASSIFIER_SCHEMA,
            response_model=OrchestratorPlan,
        )
        if candidate_id is not None:
            data.candidate_id = candidate_id
        if job_id is not None:
            data.job_id = job_id
        return data

    async def run(
        self,
        *,
        user_message: str,
        candidate_id: int | None = None,
        job_id: int | None = None,
        history_snippet: str | None = None,
    ) -> dict[str, Any]:
        plan = await self.classify(
            user_message=user_message, candidate_id=candidate_id, job_id=job_id
        )
        pipeline = plan.pipeline
        cid = plan.candidate_id
        jid = plan.job_id
        role_title = plan.role_title or ""
        freeform_cv = plan.freeform_cv_text or ""

        merged: dict[str, Any] = {"plan": plan.model_dump(), "steps": {}}

        cand_row = await tool_get_candidate(self.ctx, int(cid)) if cid else None
        job_row = await tool_get_job(self.ctx, int(jid)) if jid else None

        cv_text = freeform_cv or (cand_row.get("cv_text") if cand_row else "") or ""
        screening_out: ScreeningResult | None = None

        for step in pipeline:
            if step == "screening":
                if not cv_text and user_message:
                    cv_text = user_message
                if not cv_text:
                    merged["steps"]["screening"] = {"error": "No CV text available"}
                    continue
                screening_out = await self.screening.analyze_cv(cv_text=cv_text)
                merged["steps"]["screening"] = screening_out.model_dump()

            elif step == "matching":
                if not job_row:
                    merged["steps"]["matching"] = {"error": "job_id required for matching"}
                    continue
                if not cv_text and cand_row:
                    cv_text = cand_row.get("cv_text") or ""
                if not cv_text:
                    merged["steps"]["matching"] = {"error": "No candidate CV text"}
                    continue
                summary = None
                if screening_out:
                    summary = screening_out.summary
                elif cand_row and cand_row.get("analysis"):
                    summary = cand_row["analysis"].get("summary")
                m = await self.matching.match(
                    candidate_cv=cv_text,
                    job_requirements=job_row["requirements_text"],
                    screening_summary=summary,
                )
                merged["steps"]["matching"] = m.model_dump()

            elif step == "interview":
                rtitle = role_title or (job_row.get("title") if job_row else "") or "Software role"
                jreq = job_row.get("requirements_text") if job_row else None
                highlights = None
                if screening_out:
                    highlights = screening_out.summary
                elif cand_row and cand_row.get("analysis"):
                    highlights = cand_row["analysis"].get("summary")
                interview_out = await self.interview.generate_questions(
                    role_title=rtitle,
                    job_requirements=jreq,
                    candidate_highlights=highlights,
                )
                merged["steps"]["interview"] = interview_out.model_dump()

            elif step in ("hr_chat", "rag"):
                q = user_message
                if history_snippet:
                    q = f"{history_snippet}\n\nLatest question: {user_message}"[:8000]
                doc_type = plan.rag_doc_type if step == "rag" else None
                reply, sources = await rag_answer(
                    self.db,
                    self.redis,
                    question=q,
                    doc_type=doc_type,
                    ai=self.ai,
                )
                merged["steps"][step] = {"reply": reply, "sources": sources}

        merged["summary_text"] = self._summarize_steps(merged["steps"])
        return merged

    @staticmethod
    def _summarize_steps(steps: dict[str, Any]) -> str:
        parts: list[str] = []
        if "screening" in steps and isinstance(steps["screening"], dict) and "score" in steps["screening"]:
            s = steps["screening"]
            parts.append(f"Screening score: {s.get('score')}/10; level: {s.get('experience_level')}.")
        if "matching" in steps and isinstance(steps["matching"], dict) and "match_score" in steps["matching"]:
            m = steps["matching"]
            parts.append(f"Match: {m.get('match_score')}/100 — {m.get('explanation', '')[:400]}")
        if "interview" in steps and isinstance(steps["interview"], dict):
            parts.append("Interview questions generated (see steps.interview).")
        for key in ("hr_chat", "rag"):
            if key not in steps:
                continue
            val = steps[key]
            if isinstance(val, dict) and "reply" in val:
                parts.append(str(val.get("reply", "")))
            elif isinstance(val, str):
                parts.append(val)
        return "\n".join(parts) if parts else "Done."
