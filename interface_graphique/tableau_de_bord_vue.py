from __future__ import annotations

from decimal import Decimal

import tkinter as tk
import ttkbootstrap as ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from ttkbootstrap.constants import BOTH, LEFT, X

from interface_graphique.utilitaires import formater_fcfa
from services.tableau_bord_service import TableauBordService


class TableauDeBordVue(ttk.Frame):
    def __init__(self, master, session) -> None:
        super().__init__(master, padding=20)
        self.session = session
        self.service = TableauBordService(session)
        self.periode_var = tk.StringVar(value="Semaine en cours")
        self.figure = None
        self.axe = None
        self.canvas = None
        self.construire()
        self.actualiser()

    def carte_kpi(self, parent, titre: str, valeur: str, sous_texte: str, bootstyle: str) -> None:
        cadre = ttk.Labelframe(parent, text=titre, padding=18, bootstyle=bootstyle)
        cadre.pack(side=LEFT, expand=True, fill=X, padx=8)
        ttk.Label(cadre, text=valeur, font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(cadre, text=sous_texte, bootstyle="secondary").pack(anchor="w", pady=(4, 0))

    def construire(self) -> None:
        self.stats = self.service.calculer_statistiques()

        ligne_1 = ttk.Frame(self)
        ligne_1.pack(fill=X, pady=(0, 18))
        self.carte_kpi(ligne_1, "Ventes du jour", str(self.stats.ventes_aujourd_hui), "Transactions enregistrees aujourd'hui", "primary")
        self.carte_kpi(ligne_1, "Stock total", str(self.stats.total_unites), "Unites disponibles dans le magasin", "success")
        self.carte_kpi(ligne_1, "Alertes ouvertes", str(self.stats.total_alertes), "Notifications a traiter", "warning")
        self.carte_kpi(ligne_1, "CA total", formater_fcfa(self.stats.chiffre_affaires), "Recette cumulée en FCFA", "info")

        bloc_evolution = ttk.Labelframe(self, text="Evolution recente des ventes", padding=16)
        bloc_evolution.pack(fill=BOTH, expand=False, pady=(0, 16))

        ligne_header = ttk.Frame(bloc_evolution)
        ligne_header.pack(fill=X, pady=(0, 12))
        ttk.Label(ligne_header, text="Choisir la periode", font=("Segoe UI", 11, "bold")).pack(side=LEFT)
        self.bouton_periode = ttk.Menubutton(ligne_header, text=self.periode_var.get(), bootstyle="primary")
        self.bouton_periode.pack(side=LEFT, padx=10)
        self.menu_periode = tk.Menu(self.bouton_periode, tearoff=0)
        for libelle in ["Semaine en cours", "Semaine precedente", "Il y a 2 semaines"]:
            self.menu_periode.add_radiobutton(label=libelle, variable=self.periode_var, value=libelle, command=self.actualiser_graphique)
        self.bouton_periode.configure(menu=self.menu_periode)

        self.resume_periode = ttk.Label(ligne_header, text="", bootstyle="secondary")
        self.resume_periode.pack(side=LEFT, padx=10)

        self.axe = None
        self.figure = Figure(figsize=(9.4, 3.6), dpi=100)
        self.axe = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=bloc_evolution)
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=True)

        ligne_bas = ttk.Frame(self)
        ligne_bas.pack(fill=BOTH, expand=True)

        bloc_resume = ttk.Labelframe(ligne_bas, text="Resume pour l'utilisateur", padding=15)
        bloc_resume.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))
        texte_resume = (
            f"Aujourd'hui, {self.stats.ventes_aujourd_hui} vente(s) ont ete saisies.\n"
            f"Le stock total disponible est de {self.stats.total_unites} unite(s).\n"
            f"{self.stats.total_alertes} notification(s) attendent une action.\n"
            f"Le chiffre d'affaires cumule atteint {formater_fcfa(self.stats.chiffre_affaires)}."
        )
        ttk.Label(bloc_resume, text=texte_resume, justify="left", wraplength=360).pack(anchor="w")

        bloc_modeles = ttk.Labelframe(ligne_bas, text="Derniers modeles ajoutes", padding=15)
        bloc_modeles.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))
        for modele in self.stats.derniers_modeles:
            stock = modele.stock.quantite_actuelle if modele.stock else 0
            ttk.Label(
                bloc_modeles,
                text=f"{modele.marque.nom if modele.marque else ''} {modele.nom_modele}",
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w")
            ttk.Label(bloc_modeles, text=f"{modele.annee} | {formater_fcfa(modele.prix_vente)} | Stock {stock}", bootstyle="secondary").pack(anchor="w", pady=(0, 8))

        bloc_ventes = ttk.Labelframe(ligne_bas, text="Dernieres ventes", padding=15)
        bloc_ventes.pack(side=LEFT, fill=BOTH, expand=True)
        for vente in self.stats.dernieres_ventes:
            acheteur = vente.acheteur.prenom + " " + vente.acheteur.nom if vente.acheteur else "Aucun acheteur"
            ttk.Label(
                bloc_ventes,
                text=f"{vente.numero_vente} - {acheteur} - {formater_fcfa(vente.total_net)}",
                wraplength=340,
                justify="left",
            ).pack(anchor="w", pady=2)

        self.actualiser_graphique()

    def actualiser(self) -> None:
        self.stats = self.service.calculer_statistiques()
        self.actualiser_graphique()

    def actualiser_graphique(self) -> None:
        offsets = {
            "Semaine en cours": 0,
            "Semaine precedente": 1,
            "Il y a 2 semaines": 2,
        }
        donnees = self.service.evolution_par_semaine(offsets.get(self.periode_var.get(), 0))
        self.bouton_periode.configure(text=self.periode_var.get())
        debut, fin = donnees["periode"]
        self.resume_periode.configure(text=f"{debut.strftime('%d/%m/%Y')} au {fin.strftime('%d/%m/%Y')}")

        self.axe.clear()
        self.axe.bar(donnees["jours"], donnees["nombre"], color=["#0d6efd"] * 7)
        self.axe.set_title("Nombre de ventes par jour")
        self.axe.set_ylabel("Ventes")
        self.axe.grid(axis="y", alpha=0.2)
        self.figure.tight_layout()
        self.canvas.draw()
