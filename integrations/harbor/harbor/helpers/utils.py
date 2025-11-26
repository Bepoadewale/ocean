import json
from pathlib import Path
from typing import Any


class ObjectKind:
    PROJECT = "harbor-project"
    USER = "harbor-user"
    REPOSITORY = "harbor-repository"
    ARTIFACT = "harbor-artifact"


def json_serializer(obj: Any) -> Any:
    """Custom JSON serializer to handle Path objects."""
    if isinstance(obj, Path):
        return str(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")