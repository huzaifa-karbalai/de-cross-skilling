"""Schema check on each record before it is written (Task 4).

If the API renames or drops a field we depend on, the run must stop with a clear
error. Writing the row anyway would put NULLs in the table that look like real data.
"""

# Fields the loader needs. Dotted paths reach into nested objects.
REQUIRED_FIELDS = ("id", "title", "price", "meta.updatedAt")


class SchemaError(Exception):
    """A record is missing a field the loader depends on."""


def _lookup(record: dict, dotted: str):
    value = record
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(dotted)
        value = value[part]
    return value


def validate_record(record: dict, required=REQUIRED_FIELDS) -> None:
    missing = []
    for field in required:
        try:
            value = _lookup(record, field)
        except KeyError:
            missing.append(field)
            continue
        if value is None:
            missing.append(field)

    if missing:
        top_level = ", ".join(sorted(record)) if isinstance(record, dict) else type(record).__name__
        raise SchemaError(
            f"Record is missing required field(s) {missing}. "
            f"The API response shape may have changed. Fields received: [{top_level}]. "
            f"Nothing from this run was written."
        )


def validate_page(records: list[dict], required=REQUIRED_FIELDS) -> None:
    for record in records:
        validate_record(record, required)
