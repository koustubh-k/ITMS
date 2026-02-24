from fastapi import BackgroundTasks


def enqueue(background_tasks: BackgroundTasks, fn, *args, **kwargs):
    """
    Minimal wrapper for scheduling async/sync callables in FastAPI background tasks.
    """
    background_tasks.add_task(fn, *args, **kwargs)
