"""
Domain entity for Workspace.
Pure Python dataclass — zero framework or vendor imports.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass
class WorkspaceEntity:
    id: uuid.UUID
    name: str
    slug: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(cls, *, name: str, slug: str) -> WorkspaceEntity:
        now = datetime.now(UTC)
        return cls(
            id=uuid.uuid4(),
            name=name.strip(),
            slug=slug.lower().strip(),
            created_at=now,
            updated_at=now,
        )
