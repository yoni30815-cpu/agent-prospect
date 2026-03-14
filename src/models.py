"""Data models for the prospecting agent."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ProspectStatus(Enum):
    """Lifecycle status of a prospect."""

    NEW = "new"
    CONTACTED = "contacted"
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"
    CONVERTED = "converted"


@dataclass
class Prospect:
    """Represents a potential client."""

    name: str
    company: str
    industry: str
    email: str
    phone: Optional[str] = None
    website: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: ProspectStatus = ProspectStatus.NEW
    created_at: datetime = field(default_factory=datetime.now)
    contacted_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Serialize the prospect to a plain dictionary."""
        return {
            "name": self.name,
            "company": self.company,
            "industry": self.industry,
            "email": self.email,
            "phone": self.phone or "",
            "website": self.website or "",
            "location": self.location or "",
            "notes": self.notes or "",
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "contacted_at": self.contacted_at.isoformat() if self.contacted_at else "",
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Prospect":
        """Deserialize a prospect from a plain dictionary."""
        status = ProspectStatus(data.get("status", ProspectStatus.NEW.value))
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else datetime.now()
        )
        contacted_at = (
            datetime.fromisoformat(data["contacted_at"])
            if data.get("contacted_at")
            else None
        )
        return cls(
            name=data["name"],
            company=data["company"],
            industry=data["industry"],
            email=data["email"],
            phone=data.get("phone") or None,
            website=data.get("website") or None,
            location=data.get("location") or None,
            notes=data.get("notes") or None,
            status=status,
            created_at=created_at,
            contacted_at=contacted_at,
        )
