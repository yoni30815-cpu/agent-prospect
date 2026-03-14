"""Outreach message generator for prospects."""

from src.models import Prospect

# Templates keyed by industry for personalised first-contact messages.
_INDUSTRY_TEMPLATES: dict[str, str] = {
    "technology": (
        "Bonjour {name},\n\n"
        "Je me permets de vous contacter car {company} est active dans le secteur "
        "technologique, un domaine où nous accompagnons de nombreuses entreprises "
        "dans leur croissance.\n\n"
        "Nos solutions pourraient vous aider à optimiser vos processus et à "
        "accélérer votre développement commercial.\n\n"
        "Seriez-vous disponible pour un échange de 20 minutes cette semaine ?\n\n"
        "Cordialement,\n[Votre nom]"
    ),
    "retail": (
        "Bonjour {name},\n\n"
        "Je prends contact avec vous concernant {company}. Dans le secteur du "
        "commerce de détail, la fidélisation client et l'acquisition de nouveaux "
        "acheteurs sont des enjeux clés.\n\n"
        "Nous proposons des stratégies éprouvées pour développer votre portefeuille "
        "clients et augmenter votre chiffre d'affaires.\n\n"
        "Un appel rapide vous intéresserait-il ?\n\n"
        "Cordialement,\n[Votre nom]"
    ),
    "healthcare": (
        "Bonjour {name},\n\n"
        "En tant que professionnel de santé au sein de {company}, vous faites face "
        "à des défis uniques en matière de gestion et de relation patient.\n\n"
        "Nos outils sur mesure permettent aux structures de santé d'améliorer "
        "leur efficacité opérationnelle tout en renforçant la satisfaction des "
        "patients.\n\n"
        "Puis-je vous proposer une démonstration ?\n\n"
        "Cordialement,\n[Votre nom]"
    ),
    "finance": (
        "Bonjour {name},\n\n"
        "Je souhaite vous présenter comment nous aidons des acteurs du secteur "
        "financier comme {company} à identifier de nouvelles opportunités de "
        "croissance et à optimiser leurs processus métier.\n\n"
        "Pourriez-vous me réserver 15 minutes la semaine prochaine ?\n\n"
        "Cordialement,\n[Votre nom]"
    ),
    "education": (
        "Bonjour {name},\n\n"
        "Le secteur de l'éducation est en pleine transformation numérique et "
        "{company} a un rôle important à y jouer.\n\n"
        "Nous accompagnons les établissements éducatifs dans leur digitalisation "
        "pour améliorer l'expérience des apprenants et l'efficacité des équipes.\n\n"
        "Seriez-vous ouvert à une discussion ?\n\n"
        "Cordialement,\n[Votre nom]"
    ),
}

_DEFAULT_TEMPLATE = (
    "Bonjour {name},\n\n"
    "Je me permets de vous contacter au sujet de {company}.\n\n"
    "Nous travaillons avec des entreprises comme la vôtre pour les aider à "
    "développer leur base de clients et à atteindre leurs objectifs commerciaux.\n\n"
    "Seriez-vous disponible pour en discuter brièvement ?\n\n"
    "Cordialement,\n[Votre nom]"
)


def generate_outreach_message(prospect: Prospect) -> str:
    """Generate a personalised outreach message for *prospect*.

    The message is chosen based on the prospect's industry and personalised
    with their first name and company name.

    Args:
        prospect: The :class:`~src.models.Prospect` to contact.

    Returns:
        A formatted string ready to send as an email or message.
    """
    industry_key = prospect.industry.lower().strip()
    template = _INDUSTRY_TEMPLATES.get(industry_key, _DEFAULT_TEMPLATE)
    first_name = prospect.name.split()[0] if prospect.name else prospect.name
    return template.format(name=first_name, company=prospect.company)
