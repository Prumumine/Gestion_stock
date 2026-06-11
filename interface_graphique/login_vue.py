from __future__ import annotations

from pathlib import Path

import ttkbootstrap as ttk
from PIL import Image, ImageTk
from ttkbootstrap.constants import BOTH, LEFT, RIGHT, X

from configuration.parametres import BASE_DIR
from services.authentification_service import CompteVerrouilleErreur, ErreurAuthentification


class CadreConnexion(ttk.Frame):
    def __init__(self, master, service_authentification, callback_connexion) -> None:
        super().__init__(master, padding=0)
        self.service_authentification = service_authentification
        self.callback_connexion = callback_connexion
        self.mot_de_passe_visible = False
        self.photo_connexion = None

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        panneau_gauche = ttk.Frame(self, bootstyle="primary")
        panneau_gauche.grid(row=0, column=0, sticky="nsew")

        panneau_droit = ttk.Frame(self, padding=44)
        panneau_droit.grid(row=0, column=1, sticky="nsew")

        image = self.charger_image_connexion()
        if image is not None:
            self.photo_connexion = image
            cadre_image = ttk.Label(panneau_gauche, image=image)
            cadre_image.pack(anchor="center", padx=24, pady=(28, 18))
        else:
            cadre_image = ttk.Label(panneau_gauche, text="Gestion du stock motos", font=("Segoe UI", 20, "bold"), bootstyle="inverse-primary")
            cadre_image.pack(anchor="center", padx=24, pady=(28, 18))

        titre = ttk.Label(
            panneau_gauche,
            text="Gestion simple et claire du magasin",
            font=("Segoe UI", 16, "bold"),
            bootstyle="inverse-primary",
            justify="center",
        )
        titre.pack(anchor="center", padx=32, pady=(0, 10))

        sous_titre = ttk.Label(
            panneau_gauche,
            text="Connexion securisee pour acceder a votre espace.",
            font=("Segoe UI", 10),
            bootstyle="inverse-primary",
            justify="center",
        )
        sous_titre.pack(anchor="center", padx=32, pady=(0, 18))

        cadre = ttk.Labelframe(panneau_droit, text="Connexion", padding=28)
        cadre.pack(expand=True, fill=BOTH)

        self.email_var = ttk.StringVar(value="admin@moto.local")
        self.mot_de_passe_var = ttk.StringVar(value="Admin123!")

        ttk.Label(cadre, text="Adresse e-mail").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.email_var).pack(fill=X, pady=(0, 16))

        ttk.Label(cadre, text="Mot de passe").pack(anchor="w", pady=(0, 6))
        ligne_mdp = ttk.Frame(cadre)
        ligne_mdp.pack(fill=X, pady=(0, 16))
        self.entry_mot_de_passe = ttk.Entry(ligne_mdp, textvariable=self.mot_de_passe_var, show="*")
        self.entry_mot_de_passe.pack(side=LEFT, fill=X, expand=True)
        ttk.Button(
            ligne_mdp,
            text="👁",
            width=4,
            command=self.basculer_affichage_mot_de_passe,
            bootstyle="secondary-outline",
        ).pack(side=RIGHT, padx=(8, 0))

        self.message_var = ttk.StringVar(value="")
        ttk.Label(cadre, textvariable=self.message_var, bootstyle="danger").pack(anchor="w", pady=(0, 10))

        ttk.Button(cadre, text="Se connecter", bootstyle="primary", command=self.connexion).pack(fill=X, pady=(8, 0))

        sous_bloc = ttk.Labelframe(cadre, text="Compte demo", padding=14)
        sous_bloc.pack(fill=X, pady=(22, 0))
        ttk.Label(
            sous_bloc,
            text=(
                "Email : admin@moto.local\n"
                "Mot de passe : Admin123!\n"
                "Reference : compte administrateur cree au premier lancement."
            ),
            justify="left",
        ).pack(anchor="w")

    def charger_image_connexion(self) -> ImageTk.PhotoImage | None:
        chemin_image = BASE_DIR / "ressources" / "images" / "moto.jpg"
        if not chemin_image.exists():
            return None
        try:
            image = Image.open(chemin_image).convert("RGB")
            image.thumbnail((280, 200))
            return ImageTk.PhotoImage(image)
        except Exception:
            return None

    def basculer_affichage_mot_de_passe(self) -> None:
        self.mot_de_passe_visible = not self.mot_de_passe_visible
        self.entry_mot_de_passe.configure(show="" if self.mot_de_passe_visible else "*")

    def connexion(self) -> None:
        try:
            utilisateur = self.service_authentification.authentifier(
                self.email_var.get(),
                self.mot_de_passe_var.get(),
            )
            self.service_authentification.session.commit()
            self.message_var.set("")
            self.callback_connexion(utilisateur)
        except CompteVerrouilleErreur as exc:
            self.service_authentification.session.rollback()
            self.message_var.set(str(exc))
        except ErreurAuthentification as exc:
            self.service_authentification.session.commit()
            self.message_var.set(str(exc))
