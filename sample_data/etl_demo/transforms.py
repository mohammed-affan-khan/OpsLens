from .errors import PermanentError


def transform_row(row):
    """Validate a row and normalize its customer identifier."""
    if not row.get("customer_id"):
        raise PermanentError("Missing customer_id")
    return {**row, "customer_id": str(row["customer_id"]).strip().upper()}
