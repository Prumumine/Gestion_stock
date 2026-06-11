from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from infrastructure.modeles import Acheteur, JournalOperation, LigneVente, ModeleMoto, MouvementStock, Vente
from services.notification_service import NotificationService


class VenteService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.notifications = NotificationService(session)

    def creer_ou_chercher_acheteur(
        self,
        prenom: str,
        nom: str,
        profession: str | None,
        cnib: str,
        secteur: str | None,
        telephone: str | None = None,
    ) -> Acheteur:
        cnib_nettoye = cnib.strip()
        acheteur = self.session.scalar(select(Acheteur).where(Acheteur.cnib == cnib_nettoye))
        if acheteur is None:
            acheteur = Acheteur(
                prenom=prenom.strip(),
                nom=nom.strip(),
                profession=profession.strip() if profession else None,
                cnib=cnib_nettoye,
                secteur=secteur.strip() if secteur else None,
                telephone=telephone.strip() if telephone else None,
            )
            self.session.add(acheteur)
            self.session.flush()
        else:
            acheteur.prenom = prenom.strip()
            acheteur.nom = nom.strip()
            acheteur.profession = profession.strip() if profession else None
            acheteur.secteur = secteur.strip() if secteur else None
            acheteur.telephone = telephone.strip() if telephone else None
            self.session.add(acheteur)
        return acheteur

    def creer_vente(
        self,
        utilisateur_id: int | None,
        lignes: list[dict],
        moyen_paiement: str | None = None,
        remise: Decimal = Decimal("0"),
        acheteur_donnees: dict | None = None,
    ) -> Vente:
        acheteur = None
        if acheteur_donnees:
            acheteur = self.creer_ou_chercher_acheteur(**acheteur_donnees)

        vente = Vente(
            numero_vente=f"V-{uuid4().hex[:10].upper()}",
            acheteur_id=acheteur.id if acheteur else None,
            utilisateur_id=utilisateur_id,
            moyen_paiement=moyen_paiement,
            remise=remise,
            total_brut=Decimal("0"),
            total_net=Decimal("0"),
            statut="validee",
        )
        total_brut = Decimal("0")
        for ligne in lignes:
            modele = self.session.get(ModeleMoto, ligne["modele_id"])
            if modele is None or modele.stock is None:
                raise ValueError("Modele introuvable.")
            quantite = int(ligne["quantite"])
            if modele.stock.quantite_actuelle < quantite:
                raise ValueError(f"Stock insuffisant pour {modele.nom_modele}.")
            montant = Decimal(modele.prix_vente) * Decimal(quantite)
            total_brut += montant
            modele.stock.quantite_actuelle -= quantite
            modele.stock.quantite_vendue += quantite
            self.session.add(
                MouvementStock(
                    modele_id=modele.id,
                    utilisateur_id=utilisateur_id,
                    type_mouvement="vente",
                    quantite=quantite,
                    motif="Vente enregistree",
                    reference=vente.numero_vente,
                )
            )
            vente.lignes.append(
                LigneVente(
                    modele_id=modele.id,
                    quantite=quantite,
                    prix_unitaire=modele.prix_vente,
                    montant_ligne=montant,
                )
            )
        vente.total_brut = total_brut
        vente.total_net = max(Decimal("0"), total_brut - remise)
        self.session.add(vente)
        self.session.flush()
        self.session.add(
            JournalOperation(
                utilisateur_id=utilisateur_id,
                action="enregistrement_vente",
                entite="vente",
                entite_id=vente.id,
                details_apres=vente.numero_vente,
            )
        )
        self.notifications.verifier_reapprovisionnement()
        return vente

    def lister_ventes(self, recherche: str | None = None) -> list[Vente]:
        requete = select(Vente).order_by(Vente.date_vente.desc())
        if recherche:
            motif = f"%{recherche.strip()}%"
            requete = requete.join(Acheteur, isouter=True).where(
                or_(
                    Vente.numero_vente.ilike(motif),
                    Acheteur.prenom.ilike(motif),
                    Acheteur.nom.ilike(motif),
                    Acheteur.cnib.ilike(motif),
                )
            )
        return list(self.session.scalars(requete).all())

    def lister_modeles_vendables(self, recherche: str | None = None) -> list[ModeleMoto]:
        requete = select(ModeleMoto).where(ModeleMoto.actif.is_(True)).order_by(ModeleMoto.nom_modele)
        if recherche:
            motif = f"%{recherche.strip()}%"
            requete = requete.join(ModeleMoto.marque).where(
                or_(
                    ModeleMoto.nom_modele.ilike(motif),
                    cast(ModeleMoto.annee, String).ilike(motif),
                    ModeleMoto.description.ilike(motif),
                )
            )
        return list(self.session.scalars(requete).all())

    def chiffre_affaires_total(self) -> Decimal:
        total = self.session.scalar(select(func.coalesce(func.sum(Vente.total_net), 0)).where(Vente.statut == "validee"))
        return Decimal(total or 0)

    def evolution_par_semaine(self, semaine_offset: int = 0) -> dict:
        aujourd_hui = date.today()
        debut_semaine_courante = aujourd_hui - timedelta(days=aujourd_hui.weekday())
        debut = debut_semaine_courante - timedelta(days=7 * semaine_offset)
        fin = debut + timedelta(days=6)

        ventes = list(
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
        resultat = {
            "periode": (debut, fin),
            "jours": [jour.strftime("%a %d") for jour in jours],
            "nombre": [0] * 7,
            "ca": [Decimal("0")] * 7,
        }
        index_par_jour = {jour: index for index, jour in enumerate(jours)}
        for jour, nombre, ca in ventes:
            if jour in index_par_jour:
                index = index_par_jour[jour]
                resultat["nombre"][index] = int(nombre or 0)
                resultat["ca"][index] = Decimal(ca or 0)
        return resultat
