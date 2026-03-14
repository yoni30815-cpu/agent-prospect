"""Core prospecting agent: storage, search, filtering, and CSV export."""

import csv
import io
import json
import os
from datetime import datetime
from typing import Iterator, Optional

from src.models import Prospect, ProspectStatus


class ProspectAgent:
    """Manages a collection of prospects and exposes search / export helpers.

    Prospects are persisted as a JSON file so the agent retains state
    between CLI sessions.

    Args:
        data_file: Path to the JSON persistence file.
            Defaults to ``prospects.json`` in the current working directory.
    """

    def __init__(self, data_file: str = "prospects.json") -> None:
        self._data_file = data_file
        self._prospects: list[Prospect] = []
        self._load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """Load prospects from the JSON file (if it exists)."""
        if os.path.exists(self._data_file):
            with open(self._data_file, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            self._prospects = [Prospect.from_dict(item) for item in raw]

    def _save(self) -> None:
        """Persist all prospects to the JSON file."""
        with open(self._data_file, "w", encoding="utf-8") as fh:
            json.dump([p.to_dict() for p in self._prospects], fh, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add_prospect(self, prospect: Prospect) -> None:
        """Add *prospect* to the agent and persist immediately."""
        self._prospects.append(prospect)
        self._save()

    def remove_prospect(self, email: str) -> bool:
        """Remove the prospect identified by *email*.

        Returns:
            ``True`` if a prospect was removed, ``False`` if not found.
        """
        before = len(self._prospects)
        self._prospects = [p for p in self._prospects if p.email != email]
        if len(self._prospects) < before:
            self._save()
            return True
        return False

    def update_status(self, email: str, status: ProspectStatus) -> bool:
        """Update the status of the prospect identified by *email*.

        If the new status is :attr:`~src.models.ProspectStatus.CONTACTED`,
        ``contacted_at`` is also set to *now*.

        Returns:
            ``True`` if the prospect was found and updated, ``False`` otherwise.
        """
        for prospect in self._prospects:
            if prospect.email == email:
                prospect.status = status
                if status == ProspectStatus.CONTACTED:
                    prospect.contacted_at = datetime.now()
                self._save()
                return True
        return False

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    @property
    def prospects(self) -> list[Prospect]:
        """Return a shallow copy of all prospects."""
        return list(self._prospects)

    def search(
        self,
        *,
        industry: Optional[str] = None,
        location: Optional[str] = None,
        status: Optional[ProspectStatus] = None,
        keyword: Optional[str] = None,
    ) -> list[Prospect]:
        """Filter prospects by one or more criteria.

        All supplied criteria are combined with AND logic.

        Args:
            industry: Case-insensitive industry filter.
            location: Case-insensitive location filter.
            status: Exact status match.
            keyword: Case-insensitive substring search across
                name, company, notes, and email.

        Returns:
            A list of matching :class:`~src.models.Prospect` instances.
        """
        results: Iterator[Prospect] = iter(self._prospects)

        if industry is not None:
            ind_lower = industry.lower()
            results = (p for p in results if ind_lower in p.industry.lower())

        if location is not None:
            loc_lower = location.lower()
            results = (
                p for p in results if p.location and loc_lower in p.location.lower()
            )

        if status is not None:
            results = (p for p in results if p.status == status)

        if keyword is not None:
            kw_lower = keyword.lower()
            results = (
                p
                for p in results
                if kw_lower in p.name.lower()
                or kw_lower in p.company.lower()
                or kw_lower in p.email.lower()
                or (p.notes and kw_lower in p.notes.lower())
            )

        return list(results)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_csv(self, prospects: Optional[list[Prospect]] = None) -> str:
        """Serialise *prospects* (or all prospects) to a CSV string.

        Args:
            prospects: The subset to export.  Defaults to all prospects.

        Returns:
            A UTF-8 CSV string with a header row.
        """
        target = prospects if prospects is not None else self._prospects
        output = io.StringIO()
        fieldnames = [
            "name",
            "company",
            "industry",
            "email",
            "phone",
            "website",
            "location",
            "notes",
            "status",
            "created_at",
            "contacted_at",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for prospect in target:
            writer.writerow(prospect.to_dict())
        return output.getvalue()

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def summary(self) -> dict:
        """Return a summary of prospect counts by status."""
        counts: dict[str, int] = {s.value: 0 for s in ProspectStatus}
        for prospect in self._prospects:
            counts[prospect.status.value] += 1
        counts["total"] = len(self._prospects)
        return counts
