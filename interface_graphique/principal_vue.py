from __future__ import annotations

import tkinter as tk

import ttkbootstrap as ttk
from ttkbootstrap.constants import BOTH, LEFT, RIGHT, X

from interface_graphique.modales import FenetreApparence, FenetreParametresCompte
from interface_graphique.motos_vue import MotosVue
from interface_graphique.notifications_vue import NotificationsVue
from interface_graphique.tableau_de_bord_vue import TableauDeBordVue
from interface_graphique.ventes_vue import VentesVue
from services.compte_service import CompteService
from services.notification_service import NotificationService
from services.parametre_service import ParametreSystemeService


class FenetrePrincipale(ttk.Frame):
    def __init__(self, master, session, utilisateur, callback_deconnexion) -> None:
        super().__init__(master)
        self.master = master
        self.session = session
        self.utilisateur = utilisateur
        self.callback_deconnexion = callback_deconnexion
        self.compte_service = CompteService(session)
        self.notification_service = NotificationService(session)
        self.parametre_systeme_service = ParametreSystemeService(session)

        self.theme_initial = self.compte_service.obtenir_parametres(utilisateur).theme
        self.master.style.theme_use(self.theme_initial)

        self.sidebar = ttk.Frame(self, bootstyle="primary")
        self.sidebar.pack(side=LEFT, fill="y")

        self.conteneur = ttk.Frame(self, padding=20)
        self.conteneur.pack(side=RIGHT, fill=BOTH, expand=True)

        self.entete = ttk.Frame(self.conteneur)
        self.entete.pack(fill=X, pady=(0, 16))

        self.titre_contenu = ttk.Label(self.entete, text="Tableau de bord", font=("Segoe UI", 20, "bold"))
        self.titre_contenu.pack(side=LEFT)

        self.barre_actions = ttk.Frame(self.entete)
        self.barre_actions.pack(side=RIGHT)

        self.bouton_notifications = ttk.Button(
            self.barre_actions,
            text="🔔",
            width=4,
            bootstyle="info-outline",
            command=lambda: self.charger_vue(NotificationsVue, "Notifications"),
        )
        self.bouton_notifications.pack(side=LEFT, padx=(0, 10))
        self.badge_notifications = tk.Label(
            self.barre_actions,
            text="0",
            bg="#0d6efd",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            width=2,
        )
        self.badge_notifications.place(in_=self.bouton_notifications, relx=1, rely=0, x=-4, y=-4, anchor="ne")

        self.menu_profil = tk.Menu(self.master, tearoff=0)
        self.menu_profil.add_command(label="Apparence", command=self.ouvrir_apparence)
        self.menu_profil.add_command(label="Parametres du compte", command=self.ouvrir_parametres_compte)
        self.menu_profil.add_separator()
        self.menu_profil.add_command(label="Deconnexion", command=self.callback_deconnexion)

        self.bouton_profil = ttk.Button(
            self.barre_actions,
            text=f"👤 {self.utilisateur.nom_complet}",
            bootstyle="info-outline",
            command=self.ouvrir_menu_profil,
        )
        self.bouton_profil.pack(side=LEFT)

        self.zone_contenu = ttk.Frame(self.conteneur)
        self.zone_contenu.pack(fill=BOTH, expand=True)

        self.creer_sidebar()
        self.actualiser_compteur_notifications()
        self.charger_vue(TableauDeBordVue, "Tableau de bord")

    def creer_sidebar(self) -> None:
        titre = ttk.Label(
            self.sidebar,
            text="Gestion Stock Motos",
            font=("Segoe UI", 16, "bold"),
            bootstyle="inverse-primary",
            padding=20,
            wraplength=220,
        )
        titre.pack(anchor="w", fill=X)

        for texte, commande in [
            ("Tableau de bord", lambda: self.charger_vue(TableauDeBordVue, "Tableau de bord")),
            ("Motos", lambda: self.charger_vue(MotosVue, "Gestion des motos")),
            ("Ventes", lambda: self.charger_vue(VentesVue, "Historique des ventes")),
            ("Notifications", lambda: self.charger_vue(NotificationsVue, "Notifications")),
        ]:
            ttk.Button(self.sidebar, text=texte, bootstyle="light", command=commande).pack(fill=X, padx=16, pady=6)

        ttk.Separator(self.sidebar).pack(fill=X, padx=16, pady=20)
        ttk.Button(self.sidebar, text="Deconnexion", bootstyle="light", command=self.callback_deconnexion).pack(fill=X, padx=16)

    def vider_contenu(self) -> None:
        for widget in self.zone_contenu.winfo_children():
            widget.destroy()

    def charger_vue(self, classe_vue, titre: str = "Tableau de bord") -> None:
        self.vider_contenu()
        self.titre_contenu.configure(text=titre)
        if classe_vue in {NotificationsVue, VentesVue, MotosVue}:
            vue = classe_vue(self.zone_contenu, self.session, self.utilisateur.id)
        else:
            vue = classe_vue(self.zone_contenu, self.session)
        vue.pack(fill=BOTH, expand=True)
        self.actualiser_compteur_notifications()

    def ouvrir_menu_profil(self) -> None:
        x = self.bouton_profil.winfo_rootx()
        y = self.bouton_profil.winfo_rooty() + self.bouton_profil.winfo_height()
        self.menu_profil.tk_popup(x, y)

    def ouvrir_apparence(self) -> None:
        fenetre = FenetreApparence(self.master, self.compte_service, self.utilisateur, self.appliquer_theme)
        fenetre.grab_set()

    def ouvrir_parametres_compte(self) -> None:
        fenetre = FenetreParametresCompte(
            self.master,
            self.compte_service,
            self.utilisateur,
            self.parametre_systeme_service if self.utilisateur.role == "administrateur" else None,
            callback_mise_a_jour=self.actualiser_profil_affiche,
        )
        fenetre.grab_set()

    def appliquer_theme(self, theme: str) -> None:
        self.master.style.theme_use(theme)

    def actualiser_compteur_notifications(self) -> None:
        nombre = len(self.notification_service.lister_non_lues(self.utilisateur.id))
        self.badge_notifications.configure(text=str(nombre))
        self.badge_notifications.place_forget()
        if nombre > 0:
            texte = str(nombre) if nombre < 100 else "99+"
            self.badge_notifications.configure(text=texte)
            self.badge_notifications.place(in_=self.bouton_notifications, relx=1, rely=0, x=-2, y=-2, anchor="ne")

    def actualiser_profil_affiche(self) -> None:
        self.utilisateur = self.session.get(type(self.utilisateur), self.utilisateur.id) or self.utilisateur
        self.bouton_profil.configure(text=f"👤 {self.utilisateur.nom_complet}")
