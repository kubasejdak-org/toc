"""Sample content for a first look at the application (``TOC_DEMO_DATA``, D-017).

It is created through the normal store, only into a workspace that has no content at all, so it never overwrites or
mixes with real data.
"""

import logging
from datetime import date, timedelta

from toc.models import CaptureInput, NoteInput, Priority, ScratchpadInput, TaskInput, TaskStatus
from toc.store import Store

logger = logging.getLogger(__name__)


def seed_demo_data(store: Store, today: date | None = None) -> bool:
    """Create the sample content if the workspace is empty. Returns whether it did."""
    if not store.is_empty():
        return False
    today = today or date.today()
    store.create_capture(CaptureInput(body="Book a table for the team dinner https://example.com/restaurants"))
    store.create_capture(CaptureInput(body="Idea: weekly review checklist - inbox zero, next week's deadlines"))
    store.create_note(
        NoteInput(title="Meeting notes: roadmap sync", body="- Agree on Q1 themes\n- Decide owners", inbox=True)
    )
    store.create_note(NoteInput(title="Reading list", body="Papers and articles to read this month."))
    store.create_task(
        TaskInput(
            title="Send invoice to the client",
            priority=Priority.HIGH,
            due_date=today - timedelta(days=2),
            status=TaskStatus.BACKLOG,
        )
    )
    store.create_task(
        TaskInput(
            title="Prepare the weekly planning",
            priority=Priority.NORMAL,
            scheduled_date=today,
            status=TaskStatus.IN_PROGRESS,
        )
    )
    store.create_task(TaskInput(title="Renew the domain", priority=Priority.CRITICAL, due_date=today, flagged=True))
    store.create_task(TaskInput(title="Tidy the garage", priority=Priority.LOW, status=TaskStatus.BACKLOG))
    store.create_task(
        TaskInput(title="Order printer paper", status=TaskStatus.DONE, due_date=today - timedelta(days=5))
    )
    store.create_task(TaskInput(title="Plan the summer trip"))
    store.save_scratchpad(ScratchpadInput(body="Quick thoughts go here.\n"), store.get_scratchpad().revision)
    logger.info("Created demo data in an empty workspace")
    return True
