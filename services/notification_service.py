from __future__ import annotations

from math import ceil

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from infrastructure.modeles import ModeleMoto, Notification, ParametreSysteme


class NotificationService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def creer_notification(self, type_notification: str, titre: str, message: str, utilisateur_id: int | None = None, niveau: str = "moyen") -> Notification:
        notification = Notification(
            utilisateur_id=utilisateur_id,
            type_notification=type_notification,
            titre=titre,
            message=message,
            niveau_priorite=niveau,
            lue=False,
        )
        self.session.add(notification)
        self.session.flush()
        return notification

    def lister_non_lues(self, utilisateur_id: int | None = None) -> list[Notification]:
        requete = select(Notification).where(Notification.lue.is_(False))
        if utilisateur_id is not None:
            requete = requete.where(
                (Notification.utilisateur_id == utilisateur_id) | (Notification.utilisateur_id.is_(None))
            )
        return list(self.session.scalars(requete.order_by(Notification.date_creation.desc())).all())

    def lister_toutes(self, utilisateur_id: int | None = None) -> list[Notification]:
        requete = select(Notification)
        if utilisateur_id is not None:
            requete = requete.where(
                (Notification.utilisateur_id == utilisateur_id) | (Notification.utilisateur_id.is_(None))
            )
        return list(self.session.scalars(requete.order_by(Notification.date_creation.desc())).all())

    def obtenir(self, notification_id: int) -> Notification | None:
        return self.session.get(Notification, notification_id)

    def marquer_comme_lue(self, notification_id: int) -> None:
        notification = self.session.get(Notification, notification_id)
        if notification is not None:
            notification.lue = True
            self.session.add(notification)

    def seuil_reapprovisionnement_modele(self, modele: ModeleMoto) -> int:
        marque = modele.marque
        if marque is not None and marque.stock_cible > 0:
            return max(1, ceil(marque.stock_cible * 0.2))
        parametre_systeme = self.session.scalar(select(ParametreSysteme))
        return int(parametre_systeme.seuil_reapprovisionnement_defaut if parametre_systeme else 10)

    def verifier_reapprovisionnement(self) -> int:
        modeles = self.session.scalars(
            select(ModeleMoto)
            .where(ModeleMoto.actif.is_(True))
            .options(selectinload(ModeleMoto.marque), selectinload(ModeleMoto.stock))
        ).all()
        compteur = 0
        for modele in modeles:
            stock = modele.stock
            if stock is None:
                continue
            seuil = self.seuil_reapprovisionnement_modele(modele)
            if stock.quantite_actuelle <= seuil:
                titre = f"Reapprovisionnement - {modele.marque.nom if modele.marque else 'Marque inconnue'} - {modele.nom_modele}"
                deja_existe = self.session.scalar(
                    select(Notification.id).where(
                        Notification.type_notification == "reapprovisionnement",
                        Notification.lue.is_(False),
                        Notification.titre == titre,
                    )
                )
                if deja_existe is None:
                    self.creer_notification(
                        "reapprovisionnement",
                        titre,
                        (
                            f"Le modele {modele.nom_modele} de la marque {modele.marque.nom if modele.marque else ''} "
                            f"est passe a {stock.quantite_actuelle} unite(s). "
                            f"Seuil d'alerte: {seuil} unite(s), base sur 20% du stock cible de la marque."
                        ),
                        niveau="haut",
                    )
                    compteur += 1
        return compteur
