def normalize_username(value: str) -> str:
    """Normalize a display name for case-insensitive comparison."""
    value = value.strip()
    value = " ".join(value.split())
    value = value.casefold()
    value = value.strip()
    value = " ".join(value.split())
    return value
