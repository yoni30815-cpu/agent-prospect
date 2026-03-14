#!/usr/bin/env python3
"""Command-line interface for the prospecting agent.

Usage examples::

    # Add a prospect interactively
    python main.py add

    # List all prospects
    python main.py list

    # Search by industry
    python main.py search --industry technology

    # Update a prospect's status
    python main.py status user@example.com contacted

    # Generate an outreach message
    python main.py outreach user@example.com

    # Export all prospects to CSV
    python main.py export > prospects.csv

    # Show a summary
    python main.py summary
"""

import argparse
import sys

from src.models import Prospect, ProspectStatus
from src.outreach import generate_outreach_message
from src.prospect_agent import ProspectAgent


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prospect-agent",
        description="Agent de prospection – gérez vos prospects potentiels.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # add
    add_p = sub.add_parser("add", help="Ajouter un nouveau prospect")
    add_p.add_argument("--name", required=True, help="Nom complet du contact")
    add_p.add_argument("--company", required=True, help="Nom de l'entreprise")
    add_p.add_argument("--industry", required=True, help="Secteur d'activité")
    add_p.add_argument("--email", required=True, help="Adresse e-mail")
    add_p.add_argument("--phone", default=None, help="Numéro de téléphone")
    add_p.add_argument("--website", default=None, help="Site web")
    add_p.add_argument("--location", default=None, help="Localisation")
    add_p.add_argument("--notes", default=None, help="Notes libres")

    # list
    sub.add_parser("list", help="Lister tous les prospects")

    # search
    search_p = sub.add_parser("search", help="Rechercher des prospects")
    search_p.add_argument("--industry", default=None)
    search_p.add_argument("--location", default=None)
    search_p.add_argument("--status", default=None, choices=[s.value for s in ProspectStatus])
    search_p.add_argument("--keyword", default=None)

    # status update
    status_p = sub.add_parser("status", help="Mettre à jour le statut d'un prospect")
    status_p.add_argument("email", help="E-mail du prospect")
    status_p.add_argument(
        "new_status",
        choices=[s.value for s in ProspectStatus],
        help="Nouveau statut",
    )

    # outreach
    outreach_p = sub.add_parser("outreach", help="Générer un message de prise de contact")
    outreach_p.add_argument("email", help="E-mail du prospect")

    # export
    export_p = sub.add_parser("export", help="Exporter les prospects en CSV")
    export_p.add_argument("--industry", default=None)
    export_p.add_argument("--status", default=None, choices=[s.value for s in ProspectStatus])

    # summary
    sub.add_parser("summary", help="Afficher un résumé des prospects")

    # remove
    remove_p = sub.add_parser("remove", help="Supprimer un prospect")
    remove_p.add_argument("email", help="E-mail du prospect à supprimer")

    return parser


def _print_prospect(prospect: Prospect) -> None:
    print(
        f"  {prospect.name} <{prospect.email}> | {prospect.company} "
        f"[{prospect.industry}] | {prospect.status.value}"
        + (f" | {prospect.location}" if prospect.location else "")
    )


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    agent = ProspectAgent()

    if args.command == "add":
        prospect = Prospect(
            name=args.name,
            company=args.company,
            industry=args.industry,
            email=args.email,
            phone=args.phone,
            website=args.website,
            location=args.location,
            notes=args.notes,
        )
        agent.add_prospect(prospect)
        print(f"✅ Prospect '{args.name}' ({args.company}) ajouté avec succès.")

    elif args.command == "list":
        prospects = agent.prospects
        if not prospects:
            print("Aucun prospect enregistré.")
        else:
            print(f"{len(prospects)} prospect(s) :\n")
            for p in prospects:
                _print_prospect(p)

    elif args.command == "search":
        status = ProspectStatus(args.status) if args.status else None
        results = agent.search(
            industry=args.industry,
            location=args.location,
            status=status,
            keyword=args.keyword,
        )
        if not results:
            print("Aucun résultat.")
        else:
            print(f"{len(results)} résultat(s) :\n")
            for p in results:
                _print_prospect(p)

    elif args.command == "status":
        new_status = ProspectStatus(args.new_status)
        updated = agent.update_status(args.email, new_status)
        if updated:
            print(f"✅ Statut mis à jour → {new_status.value}")
        else:
            print(f"❌ Aucun prospect trouvé avec l'e-mail : {args.email}")
            return 1

    elif args.command == "outreach":
        matches = [p for p in agent.prospects if p.email == args.email]
        if not matches:
            print(f"❌ Aucun prospect trouvé avec l'e-mail : {args.email}")
            return 1
        prospect = matches[0]
        message = generate_outreach_message(prospect)
        print("\n--- Message de prospection ---\n")
        print(message)
        print("\n------------------------------\n")

    elif args.command == "export":
        status = ProspectStatus(args.status) if args.status else None
        prospects = agent.search(industry=args.industry, status=status)
        print(agent.export_csv(prospects))

    elif args.command == "summary":
        summary = agent.summary()
        print("📊 Résumé des prospects :\n")
        for key, count in summary.items():
            print(f"  {key:<20}: {count}")

    elif args.command == "remove":
        removed = agent.remove_prospect(args.email)
        if removed:
            print(f"✅ Prospect supprimé.")
        else:
            print(f"❌ Aucun prospect trouvé avec l'e-mail : {args.email}")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
