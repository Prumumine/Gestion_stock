from __future__ import annotations

import tkinter as tk

import ttkbootstrap as ttk
from sqlalchemy.orm import Session

from configuration.parametres import PARAMETRES
from infrastructure.connexion import creer_session, initialiser_schema
from seeders.administrateur import creer_administrateur_par_defaut
from services.authentification_service import AuthentificationService
from interface_graphique.login_vue import CadreConnexion
from interface_graphique.principal_vue import FenetrePrincipale


class ApplicationGestionMotos:
    def __init__(self) -> None:
        initialiser_schema()
        self.session = creer_session()
        creer_administrateur_par_defaut(self.session)
        self.session.commit()
        self.root = ttk.Window(themename=PARAMETRES.theme_par_defaut)
        self.root.title(PARAMETRES.nom_application)
        self.root.geometry("1400x900")
        self.root.minsize(1200, 780)
        self.utilisateur_connecte = None
        self.cadre_actif = None
        self.root.protocol("WM_DELETE_WINDOW", self.fermer_application)
        self.root._session_partagee = self.session
        self.afficher_connexion()

    def nettoyer(self) -> None:
        if self.cadre_actif is not None:
            self.cadre_actif.destroy()
            self.cadre_actif = None

    def afficher_connexion(self) -> None:
        self.nettoyer()
        self.cadre_actif = CadreConnexion(
            master=self.root,
            service_authentification=AuthentificationService(self.session),
            callback_connexion=self.reussir_connexion,
        )
        self.cadre_actif.pack(fill="both", expand=True)

    def reussir_connexion(self, utilisateur) -> None:
        self.utilisateur_connecte = utilisateur
        self.nettoyer()
        self.cadre_actif = FenetrePrincipale(
            master=self.root,
            session=self.session,
            utilisateur=utilisateur,
            callback_deconnexion=self.afficher_connexion,
        )
        self.cadre_actif.pack(fill="both", expand=True)

    def fermer_application(self) -> None:
        if self.session is not None:
            self.session.close()
        self.root.destroy()

    def executer(self) -> None:
        self.root.mainloop()
