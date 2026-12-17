"""Which tasks need attention on a given day."""

from datetime import date

from toc.models import Focus, TaskStatus, TaskSummary


def build_focus(tasks: list[TaskSummary], today: date) -> Focus:
    """Completed tasks never appear, so a done task is never overdue."""
    open_tasks = [task for task in tasks if task.status != TaskStatus.DONE]
    return Focus(
        overdue=[task for task in open_tasks if task.due_date is not None and task.due_date < today],
        due_today=[task for task in open_tasks if task.due_date == today],
        scheduled_today=[task for task in open_tasks if task.scheduled_date == today],
        flagged=[task for task in open_tasks if task.flagged],
    )
