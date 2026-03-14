"""Unit tests for src/models.py."""

from datetime import datetime

import pytest

from src.models import Prospect, ProspectStatus


def make_prospect(**kwargs) -> Prospect:
    defaults = dict(
        name="Alice Martin",
        company="TechCorp",
        industry="technology",
        email="alice@techcorp.com",
    )
    defaults.update(kwargs)
    return Prospect(**defaults)


class TestProspectDefaults:
    def test_default_status_is_new(self):
        p = make_prospect()
        assert p.status == ProspectStatus.NEW

    def test_created_at_is_set(self):
        before = datetime.now()
        p = make_prospect()
        after = datetime.now()
        assert before <= p.created_at <= after

    def test_optional_fields_default_to_none(self):
        p = make_prospect()
        assert p.phone is None
        assert p.website is None
        assert p.location is None
        assert p.notes is None
        assert p.contacted_at is None


class TestProspectSerialization:
    def test_to_dict_contains_all_keys(self):
        p = make_prospect(phone="0600000000", location="Paris", notes="VIP")
        d = p.to_dict()
        assert d["name"] == "Alice Martin"
        assert d["company"] == "TechCorp"
        assert d["industry"] == "technology"
        assert d["email"] == "alice@techcorp.com"
        assert d["phone"] == "0600000000"
        assert d["location"] == "Paris"
        assert d["notes"] == "VIP"
        assert d["status"] == "new"
        assert d["contacted_at"] == ""

    def test_from_dict_round_trip(self):
        p = make_prospect(phone="0600000000", location="Lyon", notes="Note")
        d = p.to_dict()
        restored = Prospect.from_dict(d)
        assert restored.name == p.name
        assert restored.company == p.company
        assert restored.industry == p.industry
        assert restored.email == p.email
        assert restored.phone == p.phone
        assert restored.location == p.location
        assert restored.notes == p.notes
        assert restored.status == p.status

    def test_from_dict_empty_optional_fields_become_none(self):
        p = make_prospect()
        d = p.to_dict()
        restored = Prospect.from_dict(d)
        assert restored.phone is None
        assert restored.website is None
        assert restored.location is None
        assert restored.notes is None
        assert restored.contacted_at is None

    def test_from_dict_contacted_at_is_parsed(self):
        p = make_prospect()
        p.contacted_at = datetime(2024, 1, 15, 10, 0, 0)
        d = p.to_dict()
        restored = Prospect.from_dict(d)
        assert restored.contacted_at == datetime(2024, 1, 15, 10, 0, 0)
