from __future__ import annotations

from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.modeles import Utilisateur


class ErreurAuthentification(Exception):
    pass


class CompteVerrouilleErreur(ErreurAuthentification):
    pass


class AuthentificationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.hasher = PasswordHasher()

    def authentifier(self, email: str, mot_de_passe: str) -> Utilisateur:
        utilisateur = self.session.scalar(select(Utilisateur).where(Utilisateur.email == email.strip().lower()))
        if utilisateur is None:
            raise ErreurAuthentification("Identifiants invalides.")

        if utilisateur.verrouille_jusqu_a and utilisateur.verrouille_jusqu_a > datetime.now(timezone.utc):
            raise CompteVerrouilleErreur("Compte temporairement verrouille.")

        try:
            self.hasher.verify(utilisateur.mot_de_passe_hash, mot_de_passe)
        except VerifyMismatchError as exc:
            utilisateur.tentatives_echouees += 1
            if utilisateur.tentatives_echouees >= 5:
                utilisateur.verrouille_jusqu_a = datetime.now(timezone.utc) + timedelta(minutes=15)
                utilisateur.tentatives_echouees = 0
            self.session.add(utilisateur)
            self.session.flush()
            raise ErreurAuthentification("Identifiants invalides.") from exc

        utilisateur.tentatives_echouees = 0
        utilisateur.verrouille_jusqu_a = None
        utilisateur.derniere_connexion = datetime.now(timezone.utc)
        self.session.add(utilisateur)
        self.session.flush()
        return utilisateur

