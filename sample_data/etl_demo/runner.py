"""Synthetic ETL framework for static code analysis, unrelated to Teradata."""

import time

from .errors import RetryExhausted, TransientError
from .transforms import transform_row


def run_pipeline(source, sink):
    """Read, transform and write rows. The caller supplies an idempotent sink."""
    rows_written = 0
    for row in source():
        sink(transform_row(row))
        rows_written += 1
    return rows_written


def run_job(source, sink, max_attempts=3, base_delay_seconds=0.5):
    """Retry TransientError; other exceptions propagate unchanged."""
    if max_attempts < 1 or base_delay_seconds < 0:
        raise ValueError("Invalid retry settings")
    for attempt in range(1, max_attempts + 1):
        try:
            count = run_pipeline(source, sink)
            return {"rows_written": count, "attempts": attempt}
        except TransientError as exc:
            if attempt == max_attempts:
                raise RetryExhausted("Attempt limit reached") from exc
            time.sleep(base_delay_seconds * (2 ** (attempt - 1)))
