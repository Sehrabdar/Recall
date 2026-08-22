"""
Domain entity for User.
Pure Python dataclass — zero framework or vendor imports.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class UserEntity:
    id: uuid.UUID
    email: str
    full_name: str
    hashed_password: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(
        cls,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
    ) -> "UserEntity":
        now = datetime.utcnow()
        return cls(
            id=uuid.uuid4(),
            email=email.lower().strip(),
            full_name=full_name.strip(),
            hashed_password=hashed_password,
            is_active=True,
            is_verified=False,
            created_at=now,
            updated_at=now,
        )
