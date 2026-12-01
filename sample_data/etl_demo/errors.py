"""Synthetic exception hierarchy; no database connection."""


class TransientError(Exception):
    """Retryable failure."""


class PermanentError(Exception):
    """Input or configuration failure that retrying will not repair."""


class RetryExhausted(Exception):
    """All permitted attempts failed."""
