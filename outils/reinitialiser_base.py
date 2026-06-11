from __future__ import annotations

from infrastructure.base import Base
from infrastructure.connexion import obtenir_engine
from seeders.administrateur import creer_administrateur_par_defaut
from infrastructure.connexion import creer_session


def reinitialiser_base() -> None:
    engine = obtenir_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = creer_session()
    try:
        creer_administrateur_par_defaut(session)
        session.commit()
    finally:
        session.close()


if __name__ == "__main__":
    reinitialiser_base()
