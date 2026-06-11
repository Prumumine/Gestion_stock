from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from infrastructure.modeles import ModeleMoto, Notification, ParametreSysteme, Stock, Vente


@dataclass
class StatistiquesTableauBord:
    total_modeles: int
    total_unites: int
    total_alertes: int
    chiffre_affaires: Decimal
    ventes_aujourd_hui: int
    modeles_en_alerte: int
    ventes_semaine_courante: int
    ventes_semaine_precedente: int
    ventes_2_semaines_avant: int
    derniers_modeles: list[ModeleMoto]
    dernieres_ventes: list[Vente]


class TableauBordService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def calculer_statistiques(self) -> StatistiquesTableauBord:
        total_modeles = self.session.scalar(select(func.count(ModeleMoto.id))) or 0
        total_unites = self.session.scalar(select(func.coalesce(func.sum(Stock.quantite_actuelle), 0))) or 0
        total_alertes = self.session.scalar(select(func.count(Notification.id)).where(Notification.lue.is_(False))) or 0
        chiffre_affaires = self.session.scalar(
            select(func.coalesce(func.sum(Vente.total_net), 0)).where(Vente.statut == "validee")
        ) or Decimal("0")
        ventes_aujourd_hui = self.session.scalar(
            select(func.count(Vente.id)).where(func.date(Vente.date_vente) == func.current_date())
        ) or 0
        seuil_global = self._obtenir_seuil_reapprovisionnement()
        modeles_en_alerte = self._compter_modeles_en_alerte(seuil_global)
        ventes_semaine_courante, ventes_semaine_precedente, ventes_2_semaines_avant = self._ventes_sur_trois_semaines()
        derniers_modeles = list(
            self.session.scalars(select(ModeleMoto).order_by(ModeleMoto.date_creation.desc()).limit(4)).all()
        )
        dernieres_ventes = list(self.session.scalars(select(Vente).order_by(Vente.date_vente.desc()).limit(6)).all())
        return StatistiquesTableauBord(
            total_modeles=int(total_modeles),
            total_unites=int(total_unites),
            total_alertes=int(total_alertes),
            chiffre_affaires=Decimal(chiffre_affaires),
            ventes_aujourd_hui=int(ventes_aujourd_hui),
            modeles_en_alerte=int(modeles_en_alerte),
            ventes_semaine_courante=ventes_semaine_courante,
            ventes_semaine_precedente=ventes_semaine_precedente,
            ventes_2_semaines_avant=ventes_2_semaines_avant,
            derniers_modeles=derniers_modeles,
            dernieres_ventes=dernieres_ventes,
        )

    def _obtenir_seuil_reapprovisionnement(self) -> int:
        parametre = self.session.scalar(select(ParametreSysteme))
        return int(parametre.seuil_reapprovisionnement_defaut if parametre else 10)

    def _compter_modeles_en_alerte(self, seuil_global: int) -> int:
        compteur = 0
        modeles = self.session.scalars(
            select(ModeleMoto).join(Stock).options(selectinload(ModeleMoto.marque), selectinload(ModeleMoto.stock))
        ).all()
        for modele in modeles:
            seuil_modele = self._seuil_pour_modele(modele, seuil_global)
            if modele.stock is not None and modele.stock.quantite_actuelle <= seuil_modele:
                compteur += 1
        return compteur

    def _seuil_pour_modele(self, modele: ModeleMoto, seuil_fallback: int) -> int:
        if modele.marque is not None and modele.marque.stock_cible > 0:
            return max(1, ceil(modele.marque.stock_cible * 0.2))
        return seuil_fallback

    def _ventes_sur_trois_semaines(self) -> tuple[int, int, int]:
        def compter(debut: date, fin: date) -> int:
            resultat = self.session.scalar(
                select(func.coalesce(func.count(Vente.id), 0)).where(
                    func.date(Vente.date_vente) >= debut,
                    func.date(Vente.date_vente) <= fin,
                )
            )
            return int(resultat or 0)

        aujourd_hui = date.today()
        debut_courant = aujourd_hui - timedelta(days=aujourd_hui.weekday())
        debut_precedent = debut_courant - timedelta(days=7)
        debut_avant = debut_precedent - timedelta(days=7)
        fin_courant = debut_courant + timedelta(days=6)
        fin_precedent = debut_precedent + timedelta(days=6)
        fin_avant = debut_avant + timedelta(days=6)
        return compter(debut_courant, fin_courant), compter(debut_precedent, fin_precedent), compter(debut_avant, fin_avant)

    def evolution_par_semaine(self, semaine_offset: int = 0) -> dict:
        aujourd_hui = date.today()
        debut_semaine_courante = aujourd_hui - timedelta(days=aujourd_hui.weekday())
        debut = debut_semaine_courante - timedelta(days=7 * semaine_offset)
        fin = debut + timedelta(days=6)

        lignes = list(
            self.session.execute(
                select(
                    func.date(Vente.date_vente).label("jour"),
                    func.count(Vente.id).label("nombre"),
                    func.coalesce(func.sum(Vente.total_net), 0).label("ca"),
                )
                .where(func.date(Vente.date_vente) >= debut, func.date(Vente.date_vente) <= fin)
                .group_by(func.date(Vente.date_vente))
                .order_by(func.date(Vente.date_vente))
            ).all()
        )

        jours = [debut + timedelta(days=i) for i in range(7)]
        noms_jours = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
        resultat = {
            "periode": (debut, fin),
            "jours": [f"{noms_jours[jour.weekday()]} {jour.day:02d}" for jour in jours],
            "nombre": [0] * 7,
            "ca": [Decimal("0")] * 7,
        }
        index_par_jour = {jour: index for index, jour in enumerate(jours)}
        for jour, nombre, ca in lignes:
            if jour in index_par_jour:
                index = index_par_jour[jour]
                resultat["nombre"][index] = int(nombre or 0)
                resultat["ca"][index] = Decimal(ca or 0)
        return resultat
