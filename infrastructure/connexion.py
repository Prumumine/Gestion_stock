from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from configuration.parametres import PARAMETRES
from infrastructure.base import Base


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def obtenir_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            PARAMETRES.chaine_connexion,
            echo=False,
            pool_pre_ping=True,
            future=True,
        )
    return _engine


def obtenir_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=obtenir_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            future=True,
        )
    return _session_factory


def creer_session() -> Session:
    return obtenir_session_factory()()


@contextmanager
def obtenir_session() -> Session:
    session = obtenir_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def initialiser_schema() -> None:
    engine = obtenir_engine()
    Base.metadata.create_all(bind=engine)
    _synchroniser_schema_modeles_moto(engine)


def _synchroniser_schema_modeles_moto(engine: Engine) -> None:
    inspecteur = inspect(engine)
    if "modeles_moto" not in inspecteur.get_table_names():
        return

    colonnes = {colonne["name"] for colonne in inspecteur.get_columns("modeles_moto")}
    commandes: list[str] = []

    if "type_moteur" not in colonnes:
        commandes.append(
            "ALTER TABLE modeles_moto ADD COLUMN type_moteur VARCHAR(20) NOT NULL DEFAULT 'thermique'"
        )

    if engine.dialect.name == "postgresql":
        contraintes = {contrainte.get("name") for contrainte in inspecteur.get_check_constraints("modeles_moto")}
        if "ck_modeles_cylindree_positive" in contraintes:
            commandes.append("ALTER TABLE modeles_moto DROP CONSTRAINT IF EXISTS ck_modeles_cylindree_positive")
        if "ck_modeles_cylindree_non_negative" not in contraintes:
            commandes.append(
                "ALTER TABLE modeles_moto ADD CONSTRAINT ck_modeles_cylindree_non_negative CHECK (cylindree_cc >= 0)"
            )
        if "ck_modeles_type_moteur_valide" not in contraintes:
            commandes.append(
                "ALTER TABLE modeles_moto ADD CONSTRAINT ck_modeles_type_moteur_valide "
                "CHECK (type_moteur IN ('thermique', 'electrique', 'hybride'))"
            )

    if not commandes:
        return

    with engine.begin() as connexion:
        for commande in commandes:
            connexion.execute(text(commande))

        if "type_moteur" in colonnes:
            connexion.execute(
                text(
                    "UPDATE modeles_moto "
                    "SET type_moteur = 'thermique' "
                    "WHERE type_moteur IS NULL OR trim(type_moteur) = ''"
                )
            )
