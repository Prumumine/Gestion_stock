from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.base import Base


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_complet: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="administrateur")
    statut_compte: Mapped[str] = mapped_column(String(30), nullable=False, default="actif")
    tentatives_echouees: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verrouille_jusqu_a: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    derniere_connexion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    date_mise_a_jour: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    ventes = relationship("Vente", back_populates="utilisateur")
    mouvements_stock = relationship("MouvementStock", back_populates="utilisateur")
    notifications = relationship("Notification", back_populates="utilisateur")
    parametre = relationship("ParametreUtilisateur", back_populates="utilisateur", uselist=False)
    journaux = relationship("JournalOperation", back_populates="utilisateur")

    __table_args__ = (
        CheckConstraint("length(trim(nom_complet)) > 0", name="ck_utilisateurs_nom_non_vide"),
        CheckConstraint("length(trim(email)) > 0", name="ck_utilisateurs_email_non_vide"),
    )


class Marque(Base):
    __tablename__ = "marques"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    stock_cible: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    modeles = relationship("ModeleMoto", back_populates="marque")

    __table_args__ = (
        CheckConstraint("stock_cible >= 0", name="ck_marques_stock_cible"),
    )


class ParametreSysteme(Base):
    __tablename__ = "parametres_systeme"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seuil_reapprovisionnement_defaut: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    devise: Mapped[str] = mapped_column(String(20), nullable=False, default="FCFA")
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    date_mise_a_jour: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint("seuil_reapprovisionnement_defaut >= 0", name="ck_parametres_systeme_seuil"),
    )


class Acheteur(Base):
    __tablename__ = "acheteurs"
    __table_args__ = (
        UniqueConstraint("cnib", name="uq_acheteur_cnib"),
        CheckConstraint("length(trim(prenom)) > 0", name="ck_acheteur_prenom_non_vide"),
        CheckConstraint("length(trim(nom)) > 0", name="ck_acheteur_nom_non_vide"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prenom: Mapped[str] = mapped_column(String(120), nullable=False)
    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    profession: Mapped[str | None] = mapped_column(String(150), nullable=True)
    cnib: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    secteur: Mapped[str | None] = mapped_column(String(150), nullable=True)
    telephone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ModeleMoto(Base):
    __tablename__ = "modeles_moto"
    __table_args__ = (
        UniqueConstraint("marque_id", "nom_modele", "annee", name="uq_modele_marque_nom_annee"),
        CheckConstraint("cylindree_cc >= 0", name="ck_modeles_cylindree_non_negative"),
        CheckConstraint(
            "type_moteur IN ('thermique', 'electrique', 'hybride')",
            name="ck_modeles_type_moteur_valide",
        ),
        CheckConstraint("prix_vente > 0", name="ck_modeles_prix_positif"),
        CheckConstraint("annee >= 1950", name="ck_modeles_annee_min"),
        Index("ix_modeles_marque", "marque_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    marque_id: Mapped[int] = mapped_column(ForeignKey("marques.id", ondelete="RESTRICT"), nullable=False)
    nom_modele: Mapped[str] = mapped_column(String(150), nullable=False)
    type_moteur: Mapped[str] = mapped_column(String(20), nullable=False, default="thermique")
    cylindree_cc: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    annee: Mapped[int] = mapped_column(Integer, nullable=False)
    prix_vente: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_image: Mapped[str] = mapped_column(String(20), nullable=False, default="locale")
    url_image: Mapped[str | None] = mapped_column(String(500), nullable=True)
    chemin_image_local: Mapped[str | None] = mapped_column(String(500), nullable=True)
    stock_seuil_alerte: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    date_mise_a_jour: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    marque = relationship("Marque", back_populates="modeles")
    stock = relationship("Stock", back_populates="modele", uselist=False)
    mouvements = relationship("MouvementStock", back_populates="modele")
    lignes_vente = relationship("LigneVente", back_populates="modele")


class Stock(Base):
    __tablename__ = "stocks"
    __table_args__ = (
        UniqueConstraint("modele_id", name="uq_stock_modele"),
        CheckConstraint("quantite_actuelle >= 0", name="ck_stock_quantite_non_negative"),
        CheckConstraint("quantite_reservee >= 0", name="ck_stock_reserve_non_negative"),
        CheckConstraint("quantite_vendue >= 0", name="ck_stock_vendue_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    modele_id: Mapped[int] = mapped_column(ForeignKey("modeles_moto.id", ondelete="CASCADE"), nullable=False)
    quantite_actuelle: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantite_reservee: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantite_vendue: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mis_a_jour_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    modele = relationship("ModeleMoto", back_populates="stock")


class MouvementStock(Base):
    __tablename__ = "mouvements_stock"
    __table_args__ = (
        Index("ix_mouvements_modele_date", "modele_id", "date_mouvement"),
        CheckConstraint("quantite > 0", name="ck_mouvements_quantite_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    modele_id: Mapped[int] = mapped_column(ForeignKey("modeles_moto.id", ondelete="CASCADE"), nullable=False)
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id", ondelete="SET NULL"))
    type_mouvement: Mapped[str] = mapped_column(String(20), nullable=False)
    quantite: Mapped[int] = mapped_column(Integer, nullable=False)
    motif: Mapped[str | None] = mapped_column(String(255))
    reference: Mapped[str | None] = mapped_column(String(100))
    date_mouvement: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    modele = relationship("ModeleMoto", back_populates="mouvements")
    utilisateur = relationship("Utilisateur", back_populates="mouvements_stock")


class Vente(Base):
    __tablename__ = "ventes"
    __table_args__ = (
        UniqueConstraint("numero_vente", name="uq_vente_numero"),
        Index("ix_ventes_date", "date_vente"),
        CheckConstraint("total_brut >= 0", name="ck_ventes_total_brut"),
        CheckConstraint("total_net >= 0", name="ck_ventes_total_net"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero_vente: Mapped[str] = mapped_column(String(50), nullable=False)
    acheteur_id: Mapped[int | None] = mapped_column(ForeignKey("acheteurs.id", ondelete="SET NULL"))
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id", ondelete="SET NULL"))
    date_vente: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    total_brut: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    remise: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    total_net: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    moyen_paiement: Mapped[str | None] = mapped_column(String(50))
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="validee")

    utilisateur = relationship("Utilisateur", back_populates="ventes")
    acheteur = relationship("Acheteur")
    lignes = relationship("LigneVente", back_populates="vente", cascade="all, delete-orphan")


class LigneVente(Base):
    __tablename__ = "lignes_vente"
    __table_args__ = (
        CheckConstraint("quantite > 0", name="ck_ligne_quantite_positive"),
        CheckConstraint("prix_unitaire > 0", name="ck_ligne_prix_positif"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vente_id: Mapped[int] = mapped_column(ForeignKey("ventes.id", ondelete="CASCADE"), nullable=False)
    modele_id: Mapped[int] = mapped_column(ForeignKey("modeles_moto.id", ondelete="RESTRICT"), nullable=False)
    quantite: Mapped[int] = mapped_column(Integer, nullable=False)
    prix_unitaire: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    montant_ligne: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    vente = relationship("Vente", back_populates="lignes")
    modele = relationship("ModeleMoto", back_populates="lignes_vente")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_non_lues", "lue"),
        Index("ix_notifications_date", "date_creation"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id", ondelete="SET NULL"))
    type_notification: Mapped[str] = mapped_column(String(50), nullable=False)
    titre: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    lue: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    niveau_priorite: Mapped[str] = mapped_column(String(20), nullable=False, default="moyen")
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    utilisateur = relationship("Utilisateur", back_populates="notifications")


class ParametreUtilisateur(Base):
    __tablename__ = "parametres_utilisateur"
    __table_args__ = (UniqueConstraint("utilisateur_id", name="uq_parametre_utilisateur"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id", ondelete="CASCADE"), nullable=False)
    theme: Mapped[str] = mapped_column(String(30), nullable=False, default="flatly")
    langue: Mapped[str] = mapped_column(String(10), nullable=False, default="fr")
    notifications_actives: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    utilisateur = relationship("Utilisateur", back_populates="parametre")


class JournalOperation(Base):
    __tablename__ = "journal_operations"
    __table_args__ = (
        Index("ix_journal_date", "date_operation"),
        Index("ix_journal_entite", "entite", "entite_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateurs.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entite: Mapped[str] = mapped_column(String(100), nullable=False)
    entite_id: Mapped[int | None] = mapped_column(Integer)
    details_avant: Mapped[str | None] = mapped_column(Text)
    details_apres: Mapped[str | None] = mapped_column(Text)
    date_operation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    utilisateur = relationship("Utilisateur", back_populates="journaux")
