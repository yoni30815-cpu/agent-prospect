"""Unit tests for src/prospect_agent.py."""

import json
import os
import tempfile
from datetime import datetime

import pytest

from src.models import Prospect, ProspectStatus
from src.prospect_agent import ProspectAgent


def _make_agent(tmp_path) -> ProspectAgent:
    return ProspectAgent(data_file=str(tmp_path / "prospects.json"))


def _make_prospect(
    name="Alice Martin",
    company="TechCorp",
    industry="technology",
    email="alice@techcorp.com",
    location=None,
) -> Prospect:
    return Prospect(
        name=name,
        company=company,
        industry=industry,
        email=email,
        location=location,
    )


class TestAddAndList:
    def test_add_single_prospect(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect())
        assert len(agent.prospects) == 1

    def test_add_multiple_prospects(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="a@a.com"))
        agent.add_prospect(_make_prospect(email="b@b.com"))
        assert len(agent.prospects) == 2

    def test_prospects_returns_copy(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect())
        copy = agent.prospects
        copy.clear()
        assert len(agent.prospects) == 1


class TestPersistence:
    def test_prospects_are_persisted(self, tmp_path):
        agent1 = _make_agent(tmp_path)
        agent1.add_prospect(_make_prospect())
        # Load a fresh agent from the same file
        agent2 = ProspectAgent(data_file=str(tmp_path / "prospects.json"))
        assert len(agent2.prospects) == 1
        assert agent2.prospects[0].name == "Alice Martin"

    def test_empty_on_fresh_start(self, tmp_path):
        agent = _make_agent(tmp_path)
        assert agent.prospects == []


class TestRemove:
    def test_remove_existing_prospect(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="alice@techcorp.com"))
        result = agent.remove_prospect("alice@techcorp.com")
        assert result is True
        assert agent.prospects == []

    def test_remove_nonexistent_prospect(self, tmp_path):
        agent = _make_agent(tmp_path)
        result = agent.remove_prospect("nobody@nowhere.com")
        assert result is False

    def test_remove_persists_change(self, tmp_path):
        data_file = str(tmp_path / "prospects.json")
        agent = ProspectAgent(data_file=data_file)
        agent.add_prospect(_make_prospect())
        agent.remove_prospect("alice@techcorp.com")
        agent2 = ProspectAgent(data_file=data_file)
        assert agent2.prospects == []


class TestUpdateStatus:
    def test_update_status_changes_value(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="alice@techcorp.com"))
        result = agent.update_status("alice@techcorp.com", ProspectStatus.CONTACTED)
        assert result is True
        assert agent.prospects[0].status == ProspectStatus.CONTACTED

    def test_contacted_status_sets_contacted_at(self, tmp_path):
        before = datetime.now()
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="alice@techcorp.com"))
        agent.update_status("alice@techcorp.com", ProspectStatus.CONTACTED)
        after = datetime.now()
        assert before <= agent.prospects[0].contacted_at <= after

    def test_non_contacted_status_does_not_set_contacted_at(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="alice@techcorp.com"))
        agent.update_status("alice@techcorp.com", ProspectStatus.INTERESTED)
        assert agent.prospects[0].contacted_at is None

    def test_update_status_nonexistent(self, tmp_path):
        agent = _make_agent(tmp_path)
        result = agent.update_status("nobody@nowhere.com", ProspectStatus.CONTACTED)
        assert result is False


class TestSearch:
    def _populate(self, agent: ProspectAgent) -> None:
        agent.add_prospect(_make_prospect(email="a@a.com", industry="technology", location="Paris"))
        agent.add_prospect(_make_prospect(email="b@b.com", industry="retail", location="Lyon"))
        agent.add_prospect(_make_prospect(email="c@c.com", industry="healthcare", location="Paris"))

    def test_search_by_industry(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search(industry="technology")
        assert len(results) == 1
        assert results[0].email == "a@a.com"

    def test_search_by_location(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search(location="Paris")
        assert len(results) == 2

    def test_search_by_status(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        agent.update_status("a@a.com", ProspectStatus.CONTACTED)
        results = agent.search(status=ProspectStatus.CONTACTED)
        assert len(results) == 1
        assert results[0].email == "a@a.com"

    def test_search_by_keyword_in_name(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search(keyword="alice")
        assert len(results) == 3  # all have "Alice Martin"

    def test_search_combines_criteria(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search(industry="technology", location="Paris")
        assert len(results) == 1

    def test_search_no_match(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search(industry="finance")
        assert results == []

    def test_search_no_criteria_returns_all(self, tmp_path):
        agent = _make_agent(tmp_path)
        self._populate(agent)
        results = agent.search()
        assert len(results) == 3


class TestExportCsv:
    def test_csv_has_header(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect())
        csv_output = agent.export_csv()
        first_line = csv_output.splitlines()[0]
        assert "name" in first_line
        assert "email" in first_line

    def test_csv_row_count(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="a@a.com"))
        agent.add_prospect(_make_prospect(email="b@b.com"))
        lines = [l for l in agent.export_csv().splitlines() if l.strip()]
        # header + 2 data rows
        assert len(lines) == 3

    def test_csv_subset(self, tmp_path):
        agent = _make_agent(tmp_path)
        p1 = _make_prospect(email="a@a.com")
        p2 = _make_prospect(email="b@b.com")
        agent.add_prospect(p1)
        agent.add_prospect(p2)
        csv_output = agent.export_csv([p1])
        lines = [l for l in csv_output.splitlines() if l.strip()]
        assert len(lines) == 2  # header + 1


class TestSummary:
    def test_summary_total(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="a@a.com"))
        agent.add_prospect(_make_prospect(email="b@b.com"))
        s = agent.summary()
        assert s["total"] == 2

    def test_summary_counts_by_status(self, tmp_path):
        agent = _make_agent(tmp_path)
        agent.add_prospect(_make_prospect(email="a@a.com"))
        agent.add_prospect(_make_prospect(email="b@b.com"))
        agent.update_status("a@a.com", ProspectStatus.CONTACTED)
        s = agent.summary()
        assert s[ProspectStatus.NEW.value] == 1
        assert s[ProspectStatus.CONTACTED.value] == 1

    def test_summary_all_statuses_present(self, tmp_path):
        agent = _make_agent(tmp_path)
        s = agent.summary()
        for status in ProspectStatus:
            assert status.value in s
