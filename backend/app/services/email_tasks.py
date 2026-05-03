import logging

from fastapi import BackgroundTasks

log = logging.getLogger(__name__)


def enqueue_match_notification(background: BackgroundTasks, *, to_email: str, subject: str, body: str) -> None:
    """Stub: replace with Celery / SendGrid in production."""

    async def _send():
        log.info("email_stub to=%s subject=%s body=%s", to_email, subject, body[:200])

    background.add_task(_send)
