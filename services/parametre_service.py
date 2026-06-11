from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.modeles import ParametreSysteme


class ParametreSystemeService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def obtenir(self) -> ParametreSysteme:
        parametre = self.session.scalar(select(ParametreSysteme))
        if parametre is None:
            parametre = ParametreSysteme(seuil_reapprovisionnement_defaut=10, devise="FCFA")
            self.session.add(parametre)
            self.session.flush()
        return parametre

    def mettre_a_jour(self, seuil_reapprovisionnement_defaut: int | None = None, devise: str | None = None) -> ParametreSysteme:
        parametre = self.obtenir()
        if seuil_reapprovisionnement_defaut is not None:
            if seuil_reapprovisionnement_defaut < 0:
                raise ValueError("Le seuil de reapprovisionnement doit etre positif.")
            parametre.seuil_reapprovisionnement_defaut = seuil_reapprovisionnement_defaut
        if devise is not None:
            parametre.devise = devise
        self.session.add(parametre)
        return parametre
