from __future__ import annotations

from decimal import Decimal


def formater_fcfa(valeur: Decimal | int | float | str) -> str:
    montant = int(Decimal(str(valeur)))
    return f"{montant:,}".replace(",", " ") + " FCFA"


def nettoyer_texte(valeur: str | None) -> str:
    return valeur.strip() if valeur else ""
