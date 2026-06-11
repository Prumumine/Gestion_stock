from __future__ import annotations

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.modeles import Marque, ParametreSysteme, ParametreUtilisateur, Utilisateur


MARQUES_PAR_DEFAUT = [
    "Honda",
    "Yamaha",
    "Suzuki",
    "Kawasaki",
    "BMW Motorrad",
    "Ducati",
    "KTM",
    "Aprilia",
    "Triumph Motorcycles",
    "Harley-Davidson",
    "Benelli",
    "Royal Enfield",
    "TVS Motor Company",
    "Bajaj Auto",
    "Piaggio",
]


def creer_administrateur_par_defaut(session: Session) -> Utilisateur:
    creer_parametres_systeme_par_defaut(session)
    creer_marques_par_defaut(session)

    email = "admin@moto.local"
    utilisateur = session.scalar(select(Utilisateur).where(Utilisateur.email == email))
    if utilisateur is not None:
        return utilisateur

    hasher = PasswordHasher()
    utilisateur = Utilisateur(
        nom_complet="Administrateur Systeme",
        email=email,
        mot_de_passe_hash=hasher.hash("Admin123!"),
        role="administrateur",
        statut_compte="actif",
    )
    session.add(utilisateur)
    session.flush()
    session.add(
        ParametreUtilisateur(
            utilisateur_id=utilisateur.id,
            theme="flatly",
            langue="fr",
            notifications_actives=True,
        )
    )
    return utilisateur


def creer_parametres_systeme_par_defaut(session: Session) -> None:
    parametre = session.scalar(select(ParametreSysteme))
    if parametre is None:
        session.add(ParametreSysteme(seuil_reapprovisionnement_defaut=10, devise="FCFA"))


def creer_marques_par_defaut(session: Session) -> None:
    existantes = {nom for (nom,) in session.execute(select(Marque.nom)).all()}
    for nom in MARQUES_PAR_DEFAUT:
        if nom not in existantes:
            session.add(Marque(nom=nom, stock_cible=10, actif=True))
