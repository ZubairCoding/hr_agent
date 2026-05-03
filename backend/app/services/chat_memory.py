import json
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatMessage


def new_session_id() -> str:
    return uuid4().hex


async def recent_history(db: AsyncSession, *, user_id: int, session_id: str, limit: int = 12) -> str:
    res = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    )
    rows = list(reversed(list(res.scalars().all())))
    lines = [f"{m.role}: {m.content}" for m in rows]
    return "\n".join(lines)


async def append_message(
    db: AsyncSession,
    *,
    user_id: int,
    session_id: str,
    role: str,
    content: str,
    extra: dict | None = None,
) -> ChatMessage:
    msg = ChatMessage(
        user_id=user_id,
        session_id=session_id,
        role=role,
        content=content,
        extra=json.dumps(extra) if extra else None,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg
