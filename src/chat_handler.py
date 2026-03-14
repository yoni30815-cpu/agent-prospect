"""Natural-language chat handler for the prospecting agent.

Parses French (and some English) user messages into agent actions without any
external NLP dependency.  Conversation state is passed as a plain dict so the
server remains fully stateless between requests.
"""

from __future__ import annotations

import re
from typing import Any

from src.models import Prospect, ProspectStatus
from src.outreach import generate_outreach_message
from src.prospect_agent import ProspectAgent

# ---------------------------------------------------------------------------
# Constants / lookup tables
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"[\w.+\-]+@[\w\-]+\.[a-zA-Z]{2,}")

_INDUSTRY_ALIASES: dict[str, str] = {
    "technologie": "technology",
    "tech": "technology",
    "technology": "technology",
    "informatique": "technology",
    "numérique": "technology",
    "sante": "healthcare",
    "santé": "healthcare",
    "médical": "healthcare",
    "medical": "healthcare",
    "healthcare": "healthcare",
    "hôpital": "healthcare",
    "commerce": "retail",
    "retail": "retail",
    "vente au détail": "retail",
    "vente": "retail",
    "boutique": "retail",
    "finance": "finance",
    "banque": "finance",
    "assurance": "finance",
    "éducation": "education",
    "education": "education",
    "formation": "education",
    "enseignement": "education",
}

_STATUS_ALIASES: dict[str, ProspectStatus] = {
    "new": ProspectStatus.NEW,
    "nouveau": ProspectStatus.NEW,
    "nouvelle": ProspectStatus.NEW,
    "contacted": ProspectStatus.CONTACTED,
    "contacté": ProspectStatus.CONTACTED,
    "contactée": ProspectStatus.CONTACTED,
    "interested": ProspectStatus.INTERESTED,
    "intéressé": ProspectStatus.INTERESTED,
    "intéressée": ProspectStatus.INTERESTED,
    "not_interested": ProspectStatus.NOT_INTERESTED,
    "pas intéressé": ProspectStatus.NOT_INTERESTED,
    "non intéressé": ProspectStatus.NOT_INTERESTED,
    "converted": ProspectStatus.CONVERTED,
    "converti": ProspectStatus.CONVERTED,
    "convertie": ProspectStatus.CONVERTED,
    "client": ProspectStatus.CONVERTED,
}

_STATUS_EMOJI = {
    "new": "🆕",
    "contacted": "📞",
    "interested": "⭐",
    "not_interested": "❌",
    "converted": "✅",
}

_HELP_TEXT = (
    "Voici ce que je peux faire pour vous :\n\n"
    "📋 lister – Voir tous les prospects\n"
    "➕ ajouter – Ajouter un nouveau prospect (guidé)\n"
    "🔍 rechercher [terme] – Chercher par industrie, localisation ou mot-clé\n"
    "📊 résumé – Afficher les statistiques\n"
    "✉️ message [email] – Générer un message de prise de contact\n"
    "🔄 statut [email] [statut] – Mettre à jour le statut\n"
    "    Statuts : new, contacted, interested, not_interested, converted\n"
    "🗑️ supprimer [email] – Supprimer un prospect\n"
    "📄 exporter – Exporter la liste en CSV\n\n"
    "Exemples :\n"
    "  « ajouter »\n"
    "  « rechercher technologie »\n"
    "  « message alice@example.com »\n"
    "  « statut alice@example.com contacted »"
)

# Steps used during the guided add-prospect conversation flow.
_ADD_STEPS = ("add_name", "add_company", "add_industry", "add_email")
_ADD_PROMPTS: dict[str, str] = {
    "add_name": "Quel est le nom complet du contact ?",
    "add_company": "Quel est le nom de l'entreprise ?",
    "add_industry": (
        "Quel est le secteur d'activité ?\n"
        "(ex : technologie, santé, finance, commerce, éducation)"
    ),
    "add_email": "Quelle est l'adresse e-mail du contact ?",
}

# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _extract_email(text: str) -> str | None:
    m = _EMAIL_RE.search(text)
    return m.group(0) if m else None


def _extract_status(text: str) -> ProspectStatus | None:
    lower = text.lower()
    # Sort by alias length descending so multi-word aliases match before single words.
    for alias, status in sorted(_STATUS_ALIASES.items(), key=lambda x: -len(x[0])):
        if alias in lower:
            return status
    return None


def _extract_industry(text: str) -> str | None:
    lower = text.lower()
    for alias, industry in sorted(_INDUSTRY_ALIASES.items(), key=lambda x: -len(x[0])):
        if alias in lower:
            return industry
    return None


def _detect_intent(text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in ["bonjour", "salut", "hello", "bonsoir", "hey", "hi"]):
        return "greeting"
    if any(w in lower for w in ["aide", "help", "quoi faire", "que peux", "?"]):
        return "help"
    if any(
        w in lower
        for w in [
            "ajouter",
            "ajoute",
            "nouveau prospect",
            "créer un",
            "creer un",
            "add",
            "nouveau contact",
        ]
    ):
        return "add"
    if any(
        w in lower
        for w in [
            "liste",
            "lister",
            "voir tous",
            "afficher tous",
            "tous les prospects",
            "mes prospects",
            "montrer",
        ]
    ):
        return "list"
    if any(
        w in lower
        for w in ["résumé", "resume", "summary", "stats", "statistiques", "bilan"]
    ):
        return "summary"
    if any(
        w in lower
        for w in ["recherche", "cherche", "chercher", "filtrer", "trouver", "find"]
    ):
        return "search"
    if any(
        w in lower
        for w in [
            "message pour",
            "outreach pour",
            "écrire à",
            "ecrire a",
            "prendre contact",
            "message",
            "outreach",
        ]
    ):
        return "outreach"
    if any(
        w in lower
        for w in [
            "statut",
            "status",
            "mettre à jour",
            "mettre a jour",
            "changer",
            "modifier le statut",
            "update",
        ]
    ):
        return "update_status"
    if any(
        w in lower
        for w in ["supprimer", "effacer", "retirer", "enlever", "delete", "remove"]
    ):
        return "remove"
    if any(w in lower for w in ["export", "exporter", "csv", "télécharger"]):
        return "export"
    return "unknown"


def _format_prospect_line(p: Prospect) -> str:
    emoji = _STATUS_EMOJI.get(p.status.value, "•")
    line = (
        f"  {emoji} {p.name} ({p.company}) — {p.industry} — {p.email} — {p.status.value}"
    )
    if p.location:
        line += f"\n     📍 {p.location}"
    return line


# ---------------------------------------------------------------------------
# Multi-step add flow
# ---------------------------------------------------------------------------


def _handle_add_step(
    context: dict[str, Any], text: str, agent: ProspectAgent
) -> tuple[str, dict[str, Any]]:
    step: str = context["step"]
    draft: dict[str, str] = context.get("draft", {})

    if step == "add_name":
        draft["name"] = text.strip()
        return _ADD_PROMPTS["add_company"], {"step": "add_company", "draft": draft}

    if step == "add_company":
        draft["company"] = text.strip()
        return _ADD_PROMPTS["add_industry"], {"step": "add_industry", "draft": draft}

    if step == "add_industry":
        industry = _extract_industry(text) or text.strip().lower()
        draft["industry"] = industry
        return _ADD_PROMPTS["add_email"], {"step": "add_email", "draft": draft}

    if step == "add_email":
        email = _extract_email(text)
        if not email:
            return (
                "❌ L'adresse e-mail ne semble pas valide. Veuillez réessayer.",
                context,
            )
        draft["email"] = email
        prospect = Prospect(
            name=draft["name"],
            company=draft["company"],
            industry=draft["industry"],
            email=draft["email"],
        )
        agent.add_prospect(prospect)
        reply = (
            f"✅ Prospect ajouté avec succès !\n\n"
            f"👤 {prospect.name} – {prospect.company}\n"
            f"🏭 Secteur : {prospect.industry}\n"
            f"📧 E-mail : {prospect.email}\n\n"
            f"Tapez « message {prospect.email} » pour générer un message de contact."
        )
        return reply, {}

    return "Une erreur est survenue. Tapez « aide » pour recommencer.", {}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def handle_message(
    context: dict[str, Any],
    message: str,
    agent: ProspectAgent,
) -> tuple[str, dict[str, Any]]:
    """Process a chat *message* and return ``(reply, new_context)``.

    The function is intentionally pure with respect to HTTP: it takes and
    returns a plain dict ``context`` so the caller (Flask view or test) owns
    the session lifecycle.

    Args:
        context: Ongoing conversation state (empty ``{}`` for a fresh turn).
        message: The user's raw text input.
        agent: The :class:`~src.prospect_agent.ProspectAgent` instance to use.

    Returns:
        A tuple ``(reply_text, updated_context)``.
    """
    # Validate context to guard against tampered client payloads.
    if not isinstance(context, dict):
        context = {}

    # ---- Multi-step flow continuation ------------------------------------
    if context.get("step") in _ADD_STEPS:
        return _handle_add_step(context, message, agent)

    intent = _detect_intent(message)

    # ---- Greeting --------------------------------------------------------
    if intent == "greeting":
        return (
            "Bonjour ! 😊 Comment puis-je vous aider aujourd'hui ?\n"
            "Tapez « aide » pour voir toutes les commandes disponibles.",
            {},
        )

    # ---- Help ------------------------------------------------------------
    if intent == "help":
        return _HELP_TEXT, {}

    # ---- List ------------------------------------------------------------
    if intent == "list":
        prospects = agent.prospects
        if not prospects:
            return (
                "📋 Aucun prospect enregistré pour l'instant.\n"
                "Tapez « ajouter » pour en créer un.",
                {},
            )
        lines = [f"📋 {len(prospects)} prospect(s) enregistré(s) :\n"]
        for p in prospects:
            lines.append(_format_prospect_line(p))
        return "\n".join(lines), {}

    # ---- Summary ---------------------------------------------------------
    if intent == "summary":
        s = agent.summary()
        lines = ["📊 Résumé des prospects :\n"]
        for status in ProspectStatus:
            emoji = _STATUS_EMOJI.get(status.value, "•")
            lines.append(f"  {emoji} {status.value:<20} : {s[status.value]}")
        lines.append(f"\n  📌 Total : {s['total']}")
        return "\n".join(lines), {}

    # ---- Add (start guided flow) -----------------------------------------
    if intent == "add":
        return _ADD_PROMPTS["add_name"], {"step": "add_name", "draft": {}}

    # ---- Search ----------------------------------------------------------
    if intent == "search":
        industry = _extract_industry(message)
        status = _extract_status(message)
        # Build a keyword from whatever remains after stripping command words.
        keyword_text = re.sub(
            r"\b(recherche|rechercher|cherche|chercher|filtrer|trouver|find|les|des|dans"
            r"|par|le|la|un|une|prospect|prospects)\b",
            " ",
            message,
            flags=re.IGNORECASE,
        )
        for alias in _INDUSTRY_ALIASES:
            keyword_text = re.sub(
                rf"\b{re.escape(alias)}\b", " ", keyword_text, flags=re.IGNORECASE
            )
        for alias in _STATUS_ALIASES:
            keyword_text = re.sub(
                rf"\b{re.escape(alias)}\b", " ", keyword_text, flags=re.IGNORECASE
            )
        keyword: str | None = keyword_text.strip() or None
        if keyword and len(keyword) < 2:
            keyword = None

        results = agent.search(industry=industry, status=status, keyword=keyword)
        if not results:
            parts = []
            if industry:
                parts.append(f"industrie={industry}")
            if status:
                parts.append(f"statut={status.value}")
            if keyword:
                parts.append(f"mot-clé={keyword!r}")
            desc = " & ".join(parts) if parts else "aucun critère"
            return f"🔍 Aucun prospect trouvé ({desc}).", {}
        lines = [f"🔍 {len(results)} résultat(s) :\n"]
        for p in results:
            lines.append(_format_prospect_line(p))
        return "\n".join(lines), {}

    # ---- Outreach message ------------------------------------------------
    if intent == "outreach":
        email = _extract_email(message)
        if not email:
            return (
                "✉️ Veuillez indiquer l'e-mail du prospect.\n"
                "Ex : « message alice@example.com »",
                {},
            )
        matches = [p for p in agent.prospects if p.email == email]
        if not matches:
            return f"❌ Aucun prospect trouvé avec l'e-mail : {email}", {}
        msg = generate_outreach_message(matches[0])
        return (
            f"✉️ Message de prospection pour {matches[0].name} ({matches[0].company}) :\n\n{msg}",
            {},
        )

    # ---- Update status ---------------------------------------------------
    if intent == "update_status":
        email = _extract_email(message)
        status = _extract_status(message)
        if not email:
            return (
                "🔄 Veuillez indiquer l'e-mail et le nouveau statut.\n"
                "Ex : « statut alice@example.com contacted »\n"
                "Statuts : new, contacted, interested, not_interested, converted",
                {},
            )
        if not status:
            return (
                f"🔄 Quel est le nouveau statut pour {email} ?\n"
                "Statuts disponibles : new, contacted, interested, not_interested, converted",
                {},
            )
        if agent.update_status(email, status):
            return f"✅ Statut de {email} mis à jour → {status.value}", {}
        return f"❌ Aucun prospect trouvé avec l'e-mail : {email}", {}

    # ---- Remove ----------------------------------------------------------
    if intent == "remove":
        email = _extract_email(message)
        if not email:
            return (
                "🗑️ Veuillez indiquer l'e-mail du prospect à supprimer.\n"
                "Ex : « supprimer alice@example.com »",
                {},
            )
        if agent.remove_prospect(email):
            return f"✅ Prospect {email} supprimé avec succès.", {}
        return f"❌ Aucun prospect trouvé avec l'e-mail : {email}", {}

    # ---- Export ----------------------------------------------------------
    if intent == "export":
        if not agent.prospects:
            return "📄 Aucun prospect à exporter.", {}
        csv_text = agent.export_csv()
        return f"📄 Export CSV :\n\n{csv_text}", {}

    # ---- Unknown ---------------------------------------------------------
    return (
        "🤔 Je n'ai pas compris votre demande.\n"
        "Tapez « aide » pour voir toutes les commandes disponibles.",
        {},
    )
