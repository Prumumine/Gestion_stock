from __future__ import annotations

from decimal import Decimal

from sqlalchemy import cast, or_, select, String
from sqlalchemy.orm import Session

from infrastructure.modeles import JournalOperation, Marque, ModeleMoto, MouvementStock, Stock
from services.notification_service import NotificationService


class MotoService:
    TYPES_MOTEUR = {"thermique", "electrique", "hybride"}

    def __init__(self, session: Session) -> None:
        self.session = session
        self.notifications = NotificationService(session)

    def _normaliser_type_moteur(self, valeur: object | None) -> str:
        type_moteur = str(valeur or "thermique").strip().lower()
        correspondances = {
            "electrique": "electrique",
            "électrique": "electrique",
            "thermique": "thermique",
            "hybride": "hybride",
        }
        type_moteur = correspondances.get(type_moteur, type_moteur)
        if type_moteur not in self.TYPES_MOTEUR:
            raise ValueError("Le type de moteur doit etre electrique, thermique ou hybride.")
        return type_moteur

    def _normaliser_cylindree(self, type_moteur: str, valeur: object | None) -> int:
        try:
            cylindree_cc = int(valeur or 0)
        except Exception as exc:  # pragma: no cover - garde defensive
            raise ValueError("La cylindree doit etre un nombre.") from exc
        if type_moteur == "electrique":
            return 0
        if cylindree_cc <= 0:
            raise ValueError("La cylindree doit etre superieure a 0 pour ce type de moteur.")
        return cylindree_cc

    def _normaliser_quantite(self, valeur: object | None) -> int:
        try:
            quantite = int(valeur or 0)
        except Exception as exc:  # pragma: no cover - garde defensive
            raise ValueError("La quantite doit etre un nombre.") from exc
        if quantite < 0:
            raise ValueError("La quantite initiale doit etre positive ou nulle.")
        return quantite

    def lister_marques(self) -> list[Marque]:
        return list(self.session.scalars(select(Marque).order_by(Marque.nom)).all())

    def lister_modeles(self) -> list[ModeleMoto]:
        return list(self.session.scalars(select(ModeleMoto).order_by(ModeleMoto.nom_modele)).all())

    def chercher_modeles(self, terme: str | None = None) -> list[ModeleMoto]:
        requete = select(ModeleMoto).order_by(ModeleMoto.nom_modele)
        if terme:
            motif = f"%{terme.strip()}%"
            requete = requete.join(ModeleMoto.marque).where(
                or_(
                    ModeleMoto.nom_modele.ilike(motif),
                    Marque.nom.ilike(motif),
                    ModeleMoto.type_moteur.ilike(motif),
                    ModeleMoto.description.ilike(motif),
                    cast(ModeleMoto.stock_seuil_alerte, String).ilike(motif),
                )
            )
        return list(self.session.scalars(requete).all())

    def creer_modele(
        self,
        marque_id: int,
        nom_modele: str,
        type_moteur: str,
        cylindree_cc: int,
        annee: int,
        prix_vente: Decimal,
        description: str | None = None,
        source_image: str = "locale",
        url_image: str | None = None,
        chemin_image_local: str | None = None,
        stock_seuil_alerte: int = 0,
        quantite_initiale: int = 0,
        utilisateur_id: int | None = None,
        actif: bool = True,
    ) -> ModeleMoto:
        type_moteur_normalise = self._normaliser_type_moteur(type_moteur)
        cylindree_normalisee = self._normaliser_cylindree(type_moteur_normalise, cylindree_cc)
        quantite_initiale_normalisee = self._normaliser_quantite(quantite_initiale)
        existe = self.session.scalar(
            select(ModeleMoto.id).where(
                ModeleMoto.marque_id == marque_id,
                ModeleMoto.nom_modele.ilike(nom_modele.strip()),
                ModeleMoto.annee == annee,
            )
        )
        if existe is not None:
            raise ValueError("Ce modele existe deja pour cette marque et cette annee.")
        modele = ModeleMoto(
            marque_id=marque_id,
            nom_modele=nom_modele.strip(),
            type_moteur=type_moteur_normalise,
            cylindree_cc=cylindree_normalisee,
            annee=annee,
            prix_vente=prix_vente,
            description=description,
            source_image=source_image,
            url_image=url_image,
            chemin_image_local=chemin_image_local,
            stock_seuil_alerte=stock_seuil_alerte,
            actif=actif,
        )
        self.session.add(modele)
        self.session.flush()
        self.session.add(
            Stock(
                modele_id=modele.id,
                quantite_actuelle=quantite_initiale_normalisee,
                quantite_reservee=0,
                quantite_vendue=0,
            )
        )
        if quantite_initiale_normalisee > 0:
            self.session.add(
                MouvementStock(
                    modele_id=modele.id,
                    utilisateur_id=utilisateur_id,
                    type_mouvement="entree_initiale",
                    quantite=quantite_initiale_normalisee,
                    motif="Creation initiale du modele",
                    reference=f"MODELE-{modele.id}",
                )
            )
        self.session.add(
            JournalOperation(
                utilisateur_id=utilisateur_id,
                action="creation_modele",
                entite="modele_moto",
                entite_id=modele.id,
                details_apres=nom_modele.strip(),
            )
        )
        self.notifications.verifier_reapprovisionnement()
        return modele

    def mettre_a_jour_modele(self, modele: ModeleMoto, utilisateur_id: int | None = None, **donnees: object) -> ModeleMoto:
        marque_id = donnees.get("marque_id", modele.marque_id)
        nom_modele = str(donnees.get("nom_modele", modele.nom_modele)).strip()
        annee = int(donnees.get("annee", modele.annee))
        type_moteur = self._normaliser_type_moteur(donnees.get("type_moteur", modele.type_moteur))
        cylindree_cc = self._normaliser_cylindree(type_moteur, donnees.get("cylindree_cc", modele.cylindree_cc))
        existe = self.session.scalar(
            select(ModeleMoto.id).where(
                ModeleMoto.id != modele.id,
                ModeleMoto.marque_id == marque_id,
                ModeleMoto.nom_modele.ilike(nom_modele),
                ModeleMoto.annee == annee,
            )
        )
        if existe is not None:
            raise ValueError("Un autre modele porte deja ce nom pour cette marque et cette annee.")
        for cle, valeur in donnees.items():
            if cle == "quantite_initiale":
                continue
            if hasattr(modele, cle) and valeur is not None:
                setattr(modele, cle, valeur)
        modele.type_moteur = type_moteur
        modele.cylindree_cc = cylindree_cc
        self.session.add(modele)

        if "quantite_initiale" in donnees:
            quantite_initiale = self._normaliser_quantite(donnees.get("quantite_initiale"))
            stock = modele.stock
            if stock is None:
                stock = Stock(
                    modele_id=modele.id,
                    quantite_actuelle=quantite_initiale,
                    quantite_reservee=0,
                    quantite_vendue=0,
                )
                self.session.add(stock)
                self.session.flush()
                if quantite_initiale > 0:
                    self.session.add(
                        MouvementStock(
                            modele_id=modele.id,
                            utilisateur_id=utilisateur_id,
                            type_mouvement="entree_initiale",
                            quantite=quantite_initiale,
                            motif="Creation du stock lors de la modification",
                            reference=f"MODELE-{modele.id}",
                        )
                    )
            else:
                quantite_actuelle_avant = stock.quantite_actuelle
                stock.quantite_actuelle = quantite_initiale
                self.session.add(stock)
                if quantite_actuelle_avant != quantite_initiale:
                    self.session.add(
                        MouvementStock(
                            modele_id=modele.id,
                            utilisateur_id=utilisateur_id,
                            type_mouvement="ajustement_stock",
                            quantite=abs(quantite_initiale - quantite_actuelle_avant),
                            motif=f"Ajustement du stock initial ({quantite_actuelle_avant} -> {quantite_initiale})",
                            reference=f"MODELE-{modele.id}",
                        )
                    )
        self.session.add(
            JournalOperation(
                utilisateur_id=utilisateur_id,
                action="mise_a_jour_modele",
                entite="modele_moto",
                entite_id=modele.id,
                details_apres=str(donnees),
            )
        )
        self.notifications.verifier_reapprovisionnement()
        return modele

    def supprimer_modele(self, modele: ModeleMoto, utilisateur_id: int | None = None) -> None:
        self.session.add(
            JournalOperation(
                utilisateur_id=utilisateur_id,
                action="suppression_modele",
                entite="modele_moto",
                entite_id=modele.id,
                details_avant=modele.nom_modele,
            )
        )
        self.session.delete(modele)

    def obtenir_marque_ou_creer(self, nom: str, stock_cible: int = 10) -> Marque:
        marque = self.session.scalar(select(Marque).where(Marque.nom == nom.strip()))
        if marque is None:
            marque = Marque(nom=nom.strip(), stock_cible=stock_cible, actif=True)
            self.session.add(marque)
            self.session.flush()
        return marque

    def creer_marque(self, nom: str, stock_cible: int = 10) -> Marque:
        return self.obtenir_marque_ou_creer(nom, stock_cible)
