from __future__ import annotations

from io import BytesIO

import requests
import ttkbootstrap as ttk
from PIL import Image, ImageTk
from tkinter import filedialog, messagebox
from ttkbootstrap.constants import BOTH, LEFT, RIGHT, X

from infrastructure.modeles import Marque, ModeleMoto, ParametreSysteme, Utilisateur
from interface_graphique.utilitaires import formater_fcfa, nettoyer_texte
from services.compte_service import CompteService
from services.parametre_service import ParametreSystemeService


def charger_image_depuis_source(modele: ModeleMoto, taille: tuple[int, int] = (320, 220)) -> ImageTk.PhotoImage | None:
    try:
        if modele.source_image == "url" and modele.url_image:
            reponse = requests.get(modele.url_image, timeout=8)
            reponse.raise_for_status()
            image = Image.open(BytesIO(reponse.content))
        elif modele.chemin_image_local:
            image = Image.open(modele.chemin_image_local)
        else:
            return None
        image = image.convert("RGB")
        image.thumbnail(taille)
        return ImageTk.PhotoImage(image)
    except Exception:
        return None


class FenetreMarque(ttk.Toplevel):
    def __init__(self, master, callback_enregistrement) -> None:
        super().__init__(master)
        self.callback_enregistrement = callback_enregistrement
        self.title("Ajouter une marque")
        self.geometry("420x220")
        self.resizable(False, False)

        cadre = ttk.Frame(self, padding=20)
        cadre.pack(fill=BOTH, expand=True)

        self.nom_var = ttk.StringVar()
        self.stock_cible_var = ttk.IntVar(value=10)

        ttk.Label(cadre, text="Nom de la marque").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.nom_var).pack(fill=X, pady=(0, 14))
        ttk.Label(cadre, text="Stock cible de la marque").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.stock_cible_var).pack(fill=X, pady=(0, 14))
        ttk.Button(cadre, text="Ajouter", bootstyle="primary", command=self.valider).pack(anchor="e")

    def valider(self) -> None:
        nom = nettoyer_texte(self.nom_var.get())
        if not nom:
            messagebox.showerror("Validation", "Le nom de la marque est obligatoire.")
            return
        try:
            stock_cible = int(self.stock_cible_var.get())
        except Exception:
            messagebox.showerror("Validation", "Le stock cible doit etre numerique.")
            return
        if stock_cible < 0:
            messagebox.showerror("Validation", "Le stock cible doit etre positif ou nul.")
            return
        self.callback_enregistrement(nom, stock_cible)
        self.destroy()


class FenetreApparence(ttk.Toplevel):
    def __init__(self, master, compte_service: CompteService, utilisateur: Utilisateur, callback_theme) -> None:
        super().__init__(master)
        self.compte_service = compte_service
        self.utilisateur = utilisateur
        self.callback_theme = callback_theme
        self.title("Apparence")
        self.geometry("380x250")
        self.resizable(False, False)

        cadre = ttk.Frame(self, padding=20)
        cadre.pack(fill=BOTH, expand=True)

        self.theme_var = ttk.StringVar(value=self.compte_service.obtenir_parametres(utilisateur).theme)

        ttk.Label(cadre, text="Choisir l'apparence").pack(anchor="w", pady=(0, 10))
        for label, valeur in [("Clair", "flatly"), ("Sombre", "darkly"), ("Systeme", "litera")]:
            ttk.Radiobutton(cadre, text=label, value=valeur, variable=self.theme_var).pack(anchor="w", pady=2)

        ttk.Button(cadre, text="Appliquer", bootstyle="primary", command=self.appliquer).pack(anchor="e", pady=(18, 0))

    def appliquer(self) -> None:
        parametre = self.compte_service.mettre_a_jour_apparence(self.utilisateur, self.theme_var.get())
        self.compte_service.session.commit()
        self.callback_theme(parametre.theme)
        self.destroy()


class FenetreParametresCompte(ttk.Toplevel):
    def __init__(
        self,
        master,
        compte_service: CompteService,
        utilisateur: Utilisateur,
        systeme_service: ParametreSystemeService | None = None,
        callback_mise_a_jour=None,
    ) -> None:
        super().__init__(master)
        self.compte_service = compte_service
        self.utilisateur = utilisateur
        self.systeme_service = systeme_service
        self.callback_mise_a_jour = callback_mise_a_jour
        self.title("Parametres du compte")
        self.geometry("700x500")
        self.minsize(700, 500)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=BOTH, expand=True, padx=12, pady=12)

        self._onglet_profil()
        self._onglet_securite()
        if self.systeme_service is not None:
            self._onglet_systeme()

    def _onglet_profil(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Profil")

        self.nom_var = ttk.StringVar(value=self.utilisateur.nom_complet)
        self.email_var = ttk.StringVar(value=self.utilisateur.email)

        ttk.Label(cadre, text="Nom complet").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.nom_var).pack(fill=X, pady=(0, 12))
        ttk.Label(cadre, text="Adresse e-mail").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.email_var).pack(fill=X, pady=(0, 12))
        ttk.Button(cadre, text="Enregistrer le profil", bootstyle="primary", command=self.enregistrer_profil).pack(anchor="e")

    def _onglet_securite(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Securite")

        self.ancien_mdp_var = ttk.StringVar()
        self.nouveau_mdp_var = ttk.StringVar()

        ttk.Label(cadre, text="Ancien mot de passe").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.ancien_mdp_var, show="*").pack(fill=X, pady=(0, 12))
        ttk.Label(cadre, text="Nouveau mot de passe").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.nouveau_mdp_var, show="*").pack(fill=X, pady=(0, 12))
        ttk.Button(cadre, text="Modifier le mot de passe", bootstyle="warning", command=self.changer_mot_de_passe).pack(anchor="e")

    def _onglet_systeme(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Systeme")

        parametres = self.systeme_service.obtenir()
        self.seuil_var = ttk.IntVar(value=parametres.seuil_reapprovisionnement_defaut)
        self.devise_var = ttk.StringVar(value=parametres.devise)

        ttk.Label(cadre, text="Seuil global de reapprovisionnement").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.seuil_var).pack(fill=X, pady=(0, 12))
        ttk.Label(cadre, text="Devise").pack(anchor="w", pady=(0, 6))
        ttk.Entry(cadre, textvariable=self.devise_var).pack(fill=X, pady=(0, 12))
        ttk.Button(cadre, text="Enregistrer les parametres systeme", bootstyle="primary", command=self.enregistrer_systeme).pack(anchor="e")

    def enregistrer_profil(self) -> None:
        try:
            self.compte_service.mettre_a_jour_profil(self.utilisateur, self.nom_var.get(), self.email_var.get())
            self.compte_service.session.commit()
            if self.callback_mise_a_jour is not None:
                self.callback_mise_a_jour()
            messagebox.showinfo("Profil", "Profil mis a jour.")
        except ValueError as exc:
            self.compte_service.session.rollback()
            messagebox.showerror("Profil", str(exc))

    def changer_mot_de_passe(self) -> None:
        try:
            self.compte_service.changer_mot_de_passe(
                self.utilisateur,
                self.ancien_mdp_var.get(),
                self.nouveau_mdp_var.get(),
            )
            self.compte_service.session.commit()
            messagebox.showinfo("Securite", "Mot de passe mis a jour.")
        except ValueError as exc:
            self.compte_service.session.rollback()
            messagebox.showerror("Securite", str(exc))

    def enregistrer_systeme(self) -> None:
        if self.systeme_service is None:
            return
        try:
            self.systeme_service.mettre_a_jour(
                seuil_reapprovisionnement_defaut=self.seuil_var.get(),
                devise=self.devise_var.get().strip() or "FCFA",
            )
            self.systeme_service.session.commit()
            messagebox.showinfo("Systeme", "Parametres systeme mis a jour.")
        except ValueError as exc:
            self.systeme_service.session.rollback()
            messagebox.showerror("Systeme", str(exc))


class FenetreDetailModele(ttk.Toplevel):
    def __init__(self, master, modele: ModeleMoto) -> None:
        super().__init__(master)
        self.modele = modele
        self._photo = None
        self.title(f"Details - {modele.nom_modele}")
        self.geometry("760x560")

        cadre = ttk.Frame(self, padding=18)
        cadre.pack(fill=BOTH, expand=True)

        zone_haut = ttk.Labelframe(cadre, text="Image", padding=12)
        zone_haut.pack(fill=BOTH, expand=False, pady=(0, 12))
        self.zone_image = ttk.Label(zone_haut, text="Aucune image disponible", anchor="center")
        self.zone_image.pack(fill=BOTH, expand=True)

        photo = charger_image_depuis_source(modele, taille=(420, 260))
        if photo is not None:
            self._photo = photo
            self.zone_image.configure(image=photo, text="")

        bloc_info = ttk.Labelframe(cadre, text="Informations", padding=14)
        bloc_info.pack(fill=BOTH, expand=True)

        stock = modele.stock.quantite_actuelle if modele.stock else 0
        cylindree = "-" if modele.type_moteur == "electrique" else f"{modele.cylindree_cc} cc"
        texte = [
            f"Marque: {modele.marque.nom if modele.marque else '-'}",
            f"Modele: {modele.nom_modele}",
            f"Type moteur: {modele.type_moteur.capitalize()}",
            f"Cylindree: {cylindree}",
            f"Annee: {modele.annee}",
            f"Prix: {formater_fcfa(modele.prix_vente)}",
            f"Stock actuel: {stock}",
            f"Seuil alerte: {modele.stock_seuil_alerte}",
            f"Source image: {modele.source_image}",
            f"Description: {modele.description or '-'}",
        ]
        ttk.Label(bloc_info, text="\n".join(texte), justify="left").pack(anchor="w")
