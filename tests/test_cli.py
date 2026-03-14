"""Unit tests for the CLI entry point (main.py)."""

import json
import os
import sys

import pytest

# We test main() by calling it with argv lists; it uses a fresh agent each time.
from main import main


def _run(tmp_path, *args):
    """Run main() with a temp data file injected via monkeypatching the agent."""
    # Override ProspectAgent's default data file by patching the constructor
    import src.prospect_agent as pa_module
    original_init = pa_module.ProspectAgent.__init__

    def patched_init(self, data_file="prospects.json"):
        original_init(self, data_file=str(tmp_path / "prospects.json"))

    pa_module.ProspectAgent.__init__ = patched_init
    try:
        result = main(list(args))
    finally:
        pa_module.ProspectAgent.__init__ = original_init
    return result


class TestCliAdd:
    def test_add_returns_zero(self, tmp_path):
        rc = _run(
            tmp_path,
            "add",
            "--name", "Bob Leblanc",
            "--company", "StartupX",
            "--industry", "technology",
            "--email", "bob@startupx.com",
        )
        assert rc == 0

    def test_add_persists_prospect(self, tmp_path):
        _run(
            tmp_path,
            "add",
            "--name", "Bob Leblanc",
            "--company", "StartupX",
            "--industry", "technology",
            "--email", "bob@startupx.com",
        )
        data_file = tmp_path / "prospects.json"
        data = json.loads(data_file.read_text())
        assert len(data) == 1
        assert data[0]["email"] == "bob@startupx.com"


class TestCliList:
    def test_list_empty(self, tmp_path, capsys):
        rc = _run(tmp_path, "list")
        assert rc == 0
        out = capsys.readouterr().out
        assert "Aucun prospect" in out

    def test_list_shows_prospect(self, tmp_path, capsys):
        _run(
            tmp_path,
            "add",
            "--name", "Cécile Noir",
            "--company", "AgenceY",
            "--industry", "retail",
            "--email", "cecile@agencey.com",
        )
        _run(tmp_path, "list")
        out = capsys.readouterr().out
        assert "Cécile Noir" in out or "cecile@agencey.com" in out


class TestCliStatus:
    def test_update_status_success(self, tmp_path):
        _run(
            tmp_path,
            "add",
            "--name", "Dan Smith",
            "--company", "Corp",
            "--industry", "finance",
            "--email", "dan@corp.com",
        )
        rc = _run(tmp_path, "status", "dan@corp.com", "contacted")
        assert rc == 0

    def test_update_status_not_found(self, tmp_path):
        rc = _run(tmp_path, "status", "nobody@corp.com", "contacted")
        assert rc == 1


class TestCliOutreach:
    def test_outreach_success(self, tmp_path, capsys):
        _run(
            tmp_path,
            "add",
            "--name", "Eve Durand",
            "--company", "HealthCo",
            "--industry", "healthcare",
            "--email", "eve@healthco.com",
        )
        rc = _run(tmp_path, "outreach", "eve@healthco.com")
        assert rc == 0
        out = capsys.readouterr().out
        assert "Eve" in out
        assert "HealthCo" in out

    def test_outreach_not_found(self, tmp_path):
        rc = _run(tmp_path, "outreach", "nobody@nowhere.com")
        assert rc == 1


class TestCliExport:
    def test_export_outputs_csv(self, tmp_path, capsys):
        _run(
            tmp_path,
            "add",
            "--name", "Frank Blanc",
            "--company", "EdTech",
            "--industry", "education",
            "--email", "frank@edtech.com",
        )
        rc = _run(tmp_path, "export")
        assert rc == 0
        out = capsys.readouterr().out
        assert "name" in out
        assert "frank@edtech.com" in out


class TestCliSummary:
    def test_summary_output(self, tmp_path, capsys):
        rc = _run(tmp_path, "summary")
        assert rc == 0
        out = capsys.readouterr().out
        assert "total" in out


class TestCliRemove:
    def test_remove_success(self, tmp_path):
        _run(
            tmp_path,
            "add",
            "--name", "Gwen Le",
            "--company", "Corp",
            "--industry", "retail",
            "--email", "gwen@corp.com",
        )
        rc = _run(tmp_path, "remove", "gwen@corp.com")
        assert rc == 0

    def test_remove_not_found(self, tmp_path):
        rc = _run(tmp_path, "remove", "nobody@corp.com")
        assert rc == 1
