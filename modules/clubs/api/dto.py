from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class ClubDTO:
    id: int
    name: str
    description: str
    category_id: int
    coordinator_id: int | None
    established_date: date | None
    logo_url: str
    status: str

    @property
    def is_active(self) -> bool:
        return self.status == "ACTIVE"
