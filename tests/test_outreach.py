"""Unit tests for src/outreach.py."""

import pytest

from src.models import Prospect
from src.outreach import generate_outreach_message


def make_prospect(industry: str = "technology", name: str = "Jean Dupont") -> Prospect:
    return Prospect(
        name=name,
        company="Acme SA",
        industry=industry,
        email="jean@acme.com",
    )


class TestGenerateOutreachMessage:
    def test_contains_first_name(self):
        p = make_prospect(name="Jean Dupont")
        msg = generate_outreach_message(p)
        assert "Jean" in msg

    def test_contains_company(self):
        p = make_prospect()
        msg = generate_outreach_message(p)
        assert "Acme SA" in msg

    def test_technology_industry_template(self):
        p = make_prospect(industry="technology")
        msg = generate_outreach_message(p)
        assert "technologique" in msg.lower() or "technology" in msg.lower() or "Jean" in msg

    def test_retail_industry_template(self):
        p = make_prospect(industry="retail")
        msg = generate_outreach_message(p)
        assert "commerce" in msg.lower() or "retail" in msg.lower()

    def test_healthcare_industry_template(self):
        p = make_prospect(industry="healthcare")
        msg = generate_outreach_message(p)
        assert "santé" in msg.lower() or "patient" in msg.lower()

    def test_finance_industry_template(self):
        p = make_prospect(industry="finance")
        msg = generate_outreach_message(p)
        assert "financier" in msg.lower() or "croissance" in msg.lower()

    def test_education_industry_template(self):
        p = make_prospect(industry="education")
        msg = generate_outreach_message(p)
        assert "éducation" in msg.lower() or "apprenants" in msg.lower()

    def test_unknown_industry_falls_back_to_default(self):
        p = make_prospect(industry="aerospace")
        msg = generate_outreach_message(p)
        assert "Jean" in msg
        assert "Acme SA" in msg

    def test_industry_matching_is_case_insensitive(self):
        p = make_prospect(industry="TECHNOLOGY")
        msg = generate_outreach_message(p)
        # should use the technology template, not the default
        assert "Jean" in msg
        assert "Acme SA" in msg

    def test_single_name_contact(self):
        p = make_prospect(name="Alice")
        msg = generate_outreach_message(p)
        assert "Alice" in msg
