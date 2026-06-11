from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from infrastructure.modeles import ParametreUtilisateur, Utilisateur


class CompteService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.hasher = PasswordHasher()

    def obtenir_parametres(self, utilisateur: Utilisateur) -> ParametreUtilisateur:
        if utilisateur.parametre is None:
            parametre = ParametreUtilisateur(utilisateur_id=utilisateur.id, theme="flatly", langue="fr", notifications_actives=True)
            self.session.add(parametre)
            self.session.flush()
            return parametre
        return utilisateur.parametre

    def mettre_a_jour_profil(self, utilisateur: Utilisateur, nom_complet: str, email: str) -> Utilisateur:
        nom = nom_complet.strip()
        courriel = email.strip().lower()
        if not nom or not courriel:
            raise ValueError("Le nom complet et l'adresse e-mail sont obligatoires.")
        utilisateur.nom_complet = nom
        utilisateur.email = courriel
        self.session.add(utilisateur)
        return utilisateur

    def changer_mot_de_passe(self, utilisateur: Utilisateur, ancien_mot_de_passe: str, nouveau_mot_de_passe: str) -> None:
        nouveau = nouveau_mot_de_passe.strip()
        if len(nouveau) < 8:
            raise ValueError("Le nouveau mot de passe doit contenir au moins 8 caracteres.")
        try:
            self.hasher.verify(utilisateur.mot_de_passe_hash, ancien_mot_de_passe)
        except VerifyMismatchError as exc:
            raise ValueError("L'ancien mot de passe est incorrect.") from exc
        utilisateur.mot_de_passe_hash = self.hasher.hash(nouveau)
        self.session.add(utilisateur)

    def mettre_a_jour_apparence(self, utilisateur: Utilisateur, theme: str) -> ParametreUtilisateur:
        parametre = self.obtenir_parametres(utilisateur)
        parametre.theme = theme
        self.session.add(parametre)
        return parametre
