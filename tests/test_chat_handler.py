"""Unit tests for src/chat_handler.py."""

import pytest

from src.chat_handler import handle_message
from src.models import Prospect, ProspectStatus
from src.prospect_agent import ProspectAgent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def agent(tmp_path):
    return ProspectAgent(data_file=str(tmp_path / "prospects.json"))


@pytest.fixture()
def agent_with_prospects(tmp_path):
    a = ProspectAgent(data_file=str(tmp_path / "prospects.json"))
    a.add_prospect(
        Prospect(
            name="Alice Martin",
            company="TechCorp",
            industry="technology",
            email="alice@techcorp.com",
            location="Paris",
        )
    )
    a.add_prospect(
        Prospect(
            name="Bob Dupont",
            company="HealthCo",
            industry="healthcare",
            email="bob@healthco.com",
            location="Lyon",
        )
    )
    return a


def chat(agent, message, context=None):
    """Shorthand for calling handle_message."""
    return handle_message(context or {}, message, agent)


# ---------------------------------------------------------------------------
# Greeting
# ---------------------------------------------------------------------------


class TestGreeting:
    def test_bonjour(self, agent):
        reply, ctx = chat(agent, "bonjour")
        assert "bonjour" in reply.lower() or "comment" in reply.lower()
        assert ctx == {}

    def test_salut(self, agent):
        reply, _ = chat(agent, "Salut !")
        assert reply  # non-empty

    def test_hello(self, agent):
        reply, _ = chat(agent, "hello")
        assert reply


# ---------------------------------------------------------------------------
# Help
# ---------------------------------------------------------------------------


class TestHelp:
    def test_aide(self, agent):
        reply, ctx = chat(agent, "aide")
        assert "lister" in reply.lower()
        assert "ajouter" in reply.lower()
        assert ctx == {}

    def test_help(self, agent):
        reply, _ = chat(agent, "help")
        assert "lister" in reply.lower()

    def test_question_mark(self, agent):
        reply, _ = chat(agent, "?")
        assert reply


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


class TestList:
    def test_list_empty(self, agent):
        reply, _ = chat(agent, "lister mes prospects")
        assert "aucun" in reply.lower()

    def test_list_with_prospects(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "liste")
        assert "Alice Martin" in reply
        assert "Bob Dupont" in reply

    def test_list_shows_count(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "voir tous mes prospects")
        assert "2" in reply


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


class TestSummary:
    def test_summary_contains_total(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "résumé")
        assert "total" in reply.lower()
        assert "2" in reply

    def test_summary_empty_agent(self, agent):
        reply, _ = chat(agent, "stats")
        assert "0" in reply


# ---------------------------------------------------------------------------
# Add – guided multi-step flow
# ---------------------------------------------------------------------------


class TestAddFlow:
    def test_add_starts_flow(self, agent):
        reply, ctx = chat(agent, "ajouter")
        assert "nom" in reply.lower()
        assert ctx.get("step") == "add_name"

    def test_add_name_step(self, agent):
        _, start_ctx = chat(agent, "ajouter")
        reply, ctx = chat(agent, "Marie Curie", context=start_ctx)
        assert "entreprise" in reply.lower()
        assert ctx["step"] == "add_company"
        assert ctx["draft"]["name"] == "Marie Curie"

    def test_add_company_step(self, agent):
        _, ctx = chat(agent, "ajouter")
        _, ctx = chat(agent, "Marie Curie", context=ctx)
        reply, ctx = chat(agent, "Innovatech", context=ctx)
        assert "secteur" in reply.lower()
        assert ctx["step"] == "add_industry"
        assert ctx["draft"]["company"] == "Innovatech"

    def test_add_industry_step(self, agent):
        _, ctx = chat(agent, "ajouter")
        _, ctx = chat(agent, "Marie Curie", context=ctx)
        _, ctx = chat(agent, "Innovatech", context=ctx)
        reply, ctx = chat(agent, "technologie", context=ctx)
        assert "e-mail" in reply.lower() or "email" in reply.lower()
        assert ctx["step"] == "add_email"
        assert ctx["draft"]["industry"] == "technology"

    def test_add_email_step_completes(self, agent):
        _, ctx = chat(agent, "ajouter")
        _, ctx = chat(agent, "Marie Curie", context=ctx)
        _, ctx = chat(agent, "Innovatech", context=ctx)
        _, ctx = chat(agent, "technologie", context=ctx)
        reply, ctx = chat(agent, "marie@innovatech.com", context=ctx)
        assert "✅" in reply
        assert "Marie Curie" in reply
        assert ctx == {}
        # Prospect should be persisted in the agent
        assert any(p.email == "marie@innovatech.com" for p in agent.prospects)

    def test_add_invalid_email_asks_again(self, agent):
        _, ctx = chat(agent, "ajouter")
        _, ctx = chat(agent, "Marie Curie", context=ctx)
        _, ctx = chat(agent, "Innovatech", context=ctx)
        _, ctx = chat(agent, "technologie", context=ctx)
        reply, new_ctx = chat(agent, "pas-un-email", context=ctx)
        assert "❌" in reply
        # Step should not advance
        assert new_ctx.get("step") == "add_email"


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


class TestSearch:
    def test_search_by_industry(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "rechercher technologie")
        assert "Alice Martin" in reply
        assert "Bob Dupont" not in reply

    def test_search_no_result(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "chercher finance")
        assert "aucun" in reply.lower()

    def test_search_by_keyword(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "rechercher Alice")
        assert "Alice" in reply

    def test_search_by_status(self, agent_with_prospects):
        agent_with_prospects.update_status("alice@techcorp.com", ProspectStatus.CONTACTED)
        reply, _ = chat(agent_with_prospects, "rechercher contacté")
        assert "Alice Martin" in reply


# ---------------------------------------------------------------------------
# Outreach
# ---------------------------------------------------------------------------


class TestOutreach:
    def test_outreach_with_email(self, agent_with_prospects):
        reply, ctx = chat(agent_with_prospects, "message alice@techcorp.com")
        assert "Alice" in reply
        assert "TechCorp" in reply
        assert ctx == {}

    def test_outreach_no_email(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "message")
        assert "e-mail" in reply.lower() or "email" in reply.lower()

    def test_outreach_unknown_email(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "message nobody@nowhere.com")
        assert "❌" in reply


# ---------------------------------------------------------------------------
# Update status
# ---------------------------------------------------------------------------


class TestUpdateStatus:
    def test_update_status_success(self, agent_with_prospects):
        reply, _ = chat(
            agent_with_prospects, "statut alice@techcorp.com contacted"
        )
        assert "✅" in reply
        assert "contacted" in reply

    def test_update_status_missing_email(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "changer le statut")
        assert "e-mail" in reply.lower() or "email" in reply.lower()

    def test_update_status_missing_status_value(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "statut alice@techcorp.com")
        assert "statut" in reply.lower()

    def test_update_status_unknown_email(self, agent_with_prospects):
        reply, _ = chat(
            agent_with_prospects, "statut nobody@nowhere.com contacted"
        )
        assert "❌" in reply


# ---------------------------------------------------------------------------
# Remove
# ---------------------------------------------------------------------------


class TestRemove:
    def test_remove_success(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "supprimer alice@techcorp.com")
        assert "✅" in reply
        assert not any(p.email == "alice@techcorp.com" for p in agent_with_prospects.prospects)

    def test_remove_no_email(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "supprimer")
        assert "e-mail" in reply.lower() or "email" in reply.lower()

    def test_remove_unknown_email(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "supprimer nobody@nowhere.com")
        assert "❌" in reply


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------


class TestExport:
    def test_export_non_empty(self, agent_with_prospects):
        reply, _ = chat(agent_with_prospects, "exporter")
        assert "name" in reply  # CSV header
        assert "alice@techcorp.com" in reply

    def test_export_empty(self, agent):
        reply, _ = chat(agent, "export")
        assert "aucun" in reply.lower()


# ---------------------------------------------------------------------------
# Unknown intent
# ---------------------------------------------------------------------------


class TestUnknown:
    def test_unknown_returns_guidance(self, agent):
        reply, _ = chat(agent, "xyzzy random gibberish")
        assert "aide" in reply.lower()

    def test_tampered_context_ignored(self, agent):
        # A non-dict context should be silently replaced with {}.
        reply, ctx = handle_message("not-a-dict", "aide", agent)
        assert reply  # should still respond with help text
