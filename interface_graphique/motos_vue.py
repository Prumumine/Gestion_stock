from __future__ import annotations

from decimal import Decimal
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk
from sqlalchemy import select
from ttkbootstrap.constants import BOTH, END, LEFT, RIGHT, X

from interface_graphique.modales import FenetreDetailModele, FenetreMarque, charger_image_depuis_source
from interface_graphique.utilitaires import formater_fcfa
from infrastructure.modeles import Marque, ModeleMoto
from services.moto_service import MotoService

TYPE_MOTEUR_LABELS = {
    "thermique": "Thermique",
    "electrique": "Electrique",
    "hybride": "Hybride",
}
LABELS_TYPE_MOTEUR = {label.lower(): cle for cle, label in TYPE_MOTEUR_LABELS.items()}


class FenetreModeleMoto(ttk.Toplevel):
    def __init__(self, master, service: MotoService, callback, utilisateur_id: int | None, modele: ModeleMoto | None = None) -> None:
        super().__init__(master)
        self.service = service
        self.callback = callback
        self.utilisateur_id = utilisateur_id
        self.modele = modele
        self._photo = None
        self.title("Modele de moto")
        self.geometry("900x760")
        self.minsize(900, 760)

        self.marques = self.service.lister_marques()
        self.marque_var = ttk.StringVar(value=modele.marque.nom if modele and modele.marque else (self.marques[0].nom if self.marques else ""))
        self.nom_var = ttk.StringVar(value=modele.nom_modele if modele else "")
        type_modele = modele.type_moteur if modele else "thermique"
        self.type_moteur_var = ttk.StringVar(value=TYPE_MOTEUR_LABELS.get(type_modele, "Thermique"))
        self.cylindree_var = ttk.IntVar(value=modele.cylindree_cc if modele else 125)
        self.annee_var = ttk.IntVar(value=modele.annee if modele else 2024)
        self.prix_var = ttk.StringVar(value=str(int(modele.prix_vente)) if modele else "1500000")
        self.description_var = ttk.StringVar(value=modele.description if modele and modele.description else "")
        self.seuil_var = ttk.IntVar(value=modele.stock_seuil_alerte if modele else 10)
        self.quantite_initiale_var = ttk.IntVar(value=modele.stock.quantite_actuelle if modele and modele.stock else 0)
        self.actif_var = ttk.BooleanVar(value=True if modele is None else modele.actif)
        self.type_image_var = ttk.StringVar(value=modele.source_image if modele else "url")
        self.url_image_var = ttk.StringVar(value=modele.url_image if modele and modele.url_image else "")
        self.chemin_image_var = ttk.StringVar(value=modele.chemin_image_local if modele and modele.chemin_image_local else "")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=BOTH, expand=True, padx=14, pady=14)

        self._construire_onglet_informations()
        self._construire_onglet_image()
        self.type_moteur_var.trace_add("write", lambda *_: self.actualiser_champ_cylindree())
        self.actualiser_champ_cylindree()

        self.actualiser_zone_image()

    def _construire_onglet_informations(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Informations")
        cadre.columnconfigure(1, weight=1)

        ligne_marque = ttk.Frame(cadre)
        ligne_marque.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        ttk.Label(ligne_marque, text="Marque").pack(anchor="w", pady=(0, 6))
        bloc_marque = ttk.Frame(ligne_marque)
        bloc_marque.pack(fill=X)
        self.combo_marque = ttk.Combobox(bloc_marque, textvariable=self.marque_var, values=[m.nom for m in self.marques], state="readonly")
        self.combo_marque.pack(side=LEFT, fill=X, expand=True)
        ttk.Button(bloc_marque, text="+", width=4, command=self.ajouter_marque).pack(side=RIGHT, padx=(8, 0))

        self._champ(cadre, 1, "Nom du modele", ttk.Entry(cadre, textvariable=self.nom_var))
        self._champ(
            cadre,
            2,
            "Type moteur",
            ttk.Combobox(
                cadre,
                textvariable=self.type_moteur_var,
                values=[TYPE_MOTEUR_LABELS[key] for key in ("thermique", "hybride", "electrique")],
                state="readonly",
            ),
        )
        self.champ_cylindree = ttk.Entry(cadre, textvariable=self.cylindree_var)
        self._champ(cadre, 3, "Cylindree CC", self.champ_cylindree)
        self._champ(cadre, 4, "Annee", ttk.Entry(cadre, textvariable=self.annee_var))
        self._champ(cadre, 5, "Prix de vente", ttk.Entry(cadre, textvariable=self.prix_var))
        self._champ(cadre, 6, "Seuil d'alerte", ttk.Entry(cadre, textvariable=self.seuil_var))
        self._champ(cadre, 7, "Quantite initiale", ttk.Entry(cadre, textvariable=self.quantite_initiale_var))
        self._champ(cadre, 8, "Description", ttk.Entry(cadre, textvariable=self.description_var))

        ttk.Checkbutton(cadre, text="Modele actif", variable=self.actif_var).grid(row=9, column=0, columnspan=2, sticky="w", pady=(10, 0))

        boutons = ttk.Frame(cadre)
        boutons.grid(row=10, column=0, columnspan=2, sticky="e", pady=(20, 0))
        ttk.Button(boutons, text="Enregistrer", bootstyle="primary", command=self.enregistrer).pack(side=RIGHT)
        ttk.Button(boutons, text="Voir les details", command=self.voir_details).pack(side=RIGHT, padx=10)

    def _construire_onglet_image(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Image")
        cadre.columnconfigure(0, weight=1)

        self.preview_label = ttk.Label(cadre, text="Aucun apercu disponible", anchor="center")
        self.preview_label.grid(row=0, column=0, sticky="nsew", pady=(0, 16))

        zone_source = ttk.Labelframe(cadre, text="Ajouter une image", padding=14)
        zone_source.grid(row=1, column=0, sticky="ew")
        zone_source.columnconfigure(0, weight=1)

        ttk.Label(zone_source, text="Type d'image").pack(anchor="w")
        for label, valeur in [("URL distante", "url"), ("Fichier local", "fichier")]:
            ttk.Radiobutton(zone_source, text=label, value=valeur, variable=self.type_image_var, command=self.actualiser_zone_image).pack(anchor="w", pady=2)

        self.cadre_url = ttk.Frame(zone_source)
        ttk.Label(self.cadre_url, text="URL de l'image").pack(anchor="w", pady=(8, 6))
        self.entree_url = ttk.Entry(self.cadre_url, textvariable=self.url_image_var)
        self.entree_url.pack(fill=X)
        self.url_image_var.trace_add("write", lambda *_: self.actualiser_zone_image())

        self.cadre_fichier = ttk.Frame(zone_source)
        ttk.Label(self.cadre_fichier, text="Chemin local").pack(anchor="w", pady=(8, 6))
        ligne = ttk.Frame(self.cadre_fichier)
        ligne.pack(fill=X)
        ttk.Entry(ligne, textvariable=self.chemin_image_var).pack(side=LEFT, fill=X, expand=True)
        ttk.Button(ligne, text="Parcourir", command=self.choisir_fichier).pack(side=RIGHT, padx=(8, 0))

        self.actualiser_zone_image()

    def _champ(self, parent, row: int, label: str, widget) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 12))
        widget.grid(row=row, column=1, sticky="ew", pady=6)

    def choisir_fichier(self) -> None:
        chemin = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        if chemin:
            self.chemin_image_var.set(chemin)
            self.type_image_var.set("fichier")
            self.actualiser_zone_image()

    def actualiser_zone_image(self) -> None:
        if self.type_image_var.get() == "url":
            self.cadre_fichier.pack_forget()
            self.cadre_url.pack(fill=X)
        else:
            self.cadre_url.pack_forget()
            self.cadre_fichier.pack(fill=X)
        self.actualiser_apercu()

    def actualiser_champ_cylindree(self) -> None:
        if self._type_moteur_normalise() == "electrique":
            self.champ_cylindree.configure(state="disabled")
            self.cylindree_var.set(0)
        else:
            self.champ_cylindree.configure(state="normal")

    def actualiser_apercu(self) -> None:
        modele_temp = self._construire_modele_temporaire()
        photo = charger_image_depuis_source(modele_temp, taille=(420, 260))
        if photo is not None:
            self._photo = photo
            self.preview_label.configure(image=photo, text="")
        else:
            self.preview_label.configure(image="", text="Aucun apercu disponible")

    def _type_moteur_normalise(self) -> str:
        valeur = self.type_moteur_var.get().strip().lower()
        return LABELS_TYPE_MOTEUR.get(valeur, valeur)

    def _construire_modele_temporaire(self) -> ModeleMoto:
        type_moteur = self._type_moteur_normalise()
        cylindree = 0 if type_moteur == "electrique" else max(0, self.cylindree_var.get())
        return ModeleMoto(
            marque_id=0,
            nom_modele=self.nom_var.get() or "",
            type_moteur=type_moteur,
            cylindree_cc=cylindree,
            annee=self.annee_var.get(),
            prix_vente=Decimal(self.prix_var.get().replace(",", ".") or "0"),
            description=self.description_var.get(),
            source_image=self.type_image_var.get(),
            url_image=self.url_image_var.get() if self.type_image_var.get() == "url" else None,
            chemin_image_local=self.chemin_image_var.get() if self.type_image_var.get() == "fichier" else None,
            stock_seuil_alerte=self.seuil_var.get(),
            actif=self.actif_var.get(),
        )

    def voir_details(self) -> None:
        if self.modele is not None:
            FenetreDetailModele(self, self.modele)

    def ajouter_marque(self) -> None:
        FenetreMarque(self, self._creer_marque)

    def _creer_marque(self, nom: str, stock_cible: int) -> None:
        marque = self.service.creer_marque(nom, stock_cible)
        self.service.session.commit()
        self.marques = self.service.lister_marques()
        self.combo_marque.configure(values=[m.nom for m in self.marques])
        self.marque_var.set(marque.nom)

    def enregistrer(self) -> None:
        if not self.marque_var.get():
            messagebox.showerror("Validation", "Veuillez selectionner une marque.")
            return
        marque = self.service.session.scalar(select(Marque).where(Marque.nom == self.marque_var.get()))
        if marque is None:
            messagebox.showerror("Validation", "Marque introuvable.")
            return
        nom_modele = self.nom_var.get().strip()
        if not nom_modele:
            messagebox.showerror("Validation", "Le nom du modele est obligatoire.")
            return

        type_moteur = self._type_moteur_normalise()

        try:
            annee = int(self.annee_var.get())
            prix = Decimal(str(self.prix_var.get()).replace(",", "."))
        except Exception:
            messagebox.showerror("Validation", "Les champs Cylindree, Annee et Prix doivent etre numeriques.")
            return

        if type_moteur == "electrique":
            cylindree_cc = 0
        else:
            cylindree_cc = int(self.cylindree_var.get())
            if cylindree_cc <= 0:
                messagebox.showerror("Validation", "La cylindree doit etre superieure a 0 pour ce type de moteur.")
                return
        if annee < 1950:
            messagebox.showerror("Validation", "L'annee doit etre superieure ou egale a 1950.")
            return
        if prix <= 0:
            messagebox.showerror("Validation", "Le prix de vente doit etre superieur a 0.")
            return

        donnees = dict(
            marque_id=marque.id,
            nom_modele=nom_modele,
            type_moteur=type_moteur,
            cylindree_cc=cylindree_cc,
            annee=annee,
            prix_vente=prix,
            description=self.description_var.get().strip() or None,
            source_image=self.type_image_var.get(),
            url_image=self.url_image_var.get().strip() if self.type_image_var.get() == "url" else None,
            chemin_image_local=self.chemin_image_var.get().strip() if self.type_image_var.get() == "fichier" else None,
            quantite_initiale=self.quantite_initiale_var.get(),
        )
        try:
            if self.modele is None:
                self.service.creer_modele(
                    actif=self.actif_var.get(),
                    stock_seuil_alerte=self.seuil_var.get(),
                    utilisateur_id=self.utilisateur_id,
                    **donnees,
                )
            else:
                self.service.mettre_a_jour_modele(
                    self.modele,
                    utilisateur_id=self.utilisateur_id,
                    actif=self.actif_var.get(),
                    stock_seuil_alerte=self.seuil_var.get(),
                    **donnees,
                )
            self.service.session.commit()
            self.service.session.expire_all()
            self.callback()
            self.destroy()
        except ValueError as exc:
            self.service.session.rollback()
            messagebox.showerror("Validation", str(exc))


class MotosVue(ttk.Frame):
    def __init__(self, master, session, utilisateur_id: int | None = None) -> None:
        super().__init__(master, padding=20)
        self.session = session
        self.utilisateur_id = utilisateur_id
        self.service = MotoService(session)
        self._photo = None
        self.style = ttk.Style()
        self.style.configure("Motos.Treeview", rowheight=34)
        self.filtre_faible_var = ttk.BooleanVar(value=False)
        self.construire()
        self.actualiser()

    def construire(self) -> None:
        barre = ttk.Frame(self)
        barre.pack(fill=X, pady=(0, 12))
        self.recherche_var = ttk.StringVar()
        champ = ttk.Entry(barre, textvariable=self.recherche_var, width=42)
        champ.pack(side=LEFT)
        champ.bind("<KeyRelease>", lambda _evt: self.actualiser())
        ttk.Button(barre, text="Ajouter", bootstyle="primary", command=self.ouvrir_ajout).pack(side=LEFT, padx=8)
        ttk.Button(barre, text="Actualiser", command=self.actualiser).pack(side=LEFT)
        ttk.Checkbutton(barre, text="Stock faible", variable=self.filtre_faible_var, command=self.actualiser).pack(side=LEFT, padx=(8, 0))
        ttk.Button(barre, text="Voir les details", bootstyle="secondary", command=self.ouvrir_details_selection).pack(side=RIGHT)
        ttk.Button(barre, text="Supprimer", bootstyle="danger", command=self.supprimer_selection).pack(side=RIGHT, padx=8)
        ttk.Button(barre, text="Modifier", bootstyle="warning", command=self.ouvrir_modification).pack(side=RIGHT)

        corps = ttk.Frame(self)
        corps.pack(fill=BOTH, expand=True)

        gauche = ttk.Labelframe(corps, text="Catalogue", padding=10)
        gauche.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        colonnes = ("id", "marque", "modele", "type_moteur", "cylindree", "annee", "prix", "stock")
        self.tree = ttk.Treeview(gauche, columns=colonnes, show="headings", height=18, style="Motos.Treeview")
        titres = {
            "id": "ID",
            "marque": "Marque",
            "modele": "Modele",
            "type_moteur": "Type",
            "cylindree": "Cylindree",
            "annee": "Annee",
            "prix": "Prix",
            "stock": "Stock",
        }
        for colonne in colonnes:
            self.tree.heading(colonne, text=titres[colonne])
            largeur = 120 if colonne in {"marque", "modele", "type_moteur"} else 110
            self.tree.column(colonne, width=largeur, anchor="center", stretch=True)
        self.tree.tag_configure("stock_faible", foreground="#b91c1c", font=("Segoe UI", 9, "bold"))
        self.tree.pack(fill=BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _evt: self.afficher_detail_selection())

        droite = ttk.Labelframe(corps, text="Apercu", padding=14)
        droite.pack(side=RIGHT, fill=BOTH, expand=True)

        self.image_detail = ttk.Label(droite, text="Selectionnez un modele pour voir son image", anchor="center")
        self.image_detail.pack(fill=BOTH, expand=False, pady=(0, 12))
        self.texte_detail = ttk.Label(droite, text="", justify="left")
        self.texte_detail.pack(fill=BOTH, expand=True)

    def actualiser(self) -> None:
        self.session.expire_all()
        recherche = self.recherche_var.get().strip() or None
        modeles = self.service.chercher_modeles(recherche)
        for ligne in self.tree.get_children():
            self.tree.delete(ligne)
        for modele in modeles:
            stock = modele.stock.quantite_actuelle if modele.stock else 0
            seuil = modele.stock_seuil_alerte or 0
            if self.filtre_faible_var.get() and stock >= seuil:
                continue
            cylindree_affichee = "-" if modele.type_moteur == "electrique" else modele.cylindree_cc
            tags = ("stock_faible",) if seuil > 0 and stock < seuil else ()
            self.tree.insert(
                "",
                END,
                values=(
                    modele.id,
                    modele.marque.nom if modele.marque else "",
                    modele.nom_modele,
                    TYPE_MOTEUR_LABELS.get(modele.type_moteur, modele.type_moteur),
                    cylindree_affichee,
                    modele.annee,
                    formater_fcfa(modele.prix_vente),
                    stock,
                ),
                tags=tags,
            )
        self.afficher_detail_selection()

    def modele_selectionne(self) -> ModeleMoto | None:
        selection = self.tree.selection()
        if not selection:
            return None
        identifiant = int(self.tree.item(selection[0], "values")[0])
        return self.session.get(ModeleMoto, identifiant)

    def afficher_detail_selection(self) -> None:
        modele = self.modele_selectionne()
        if modele is None:
            self.image_detail.configure(text="Selectionnez un modele pour voir son image", image="")
            self.texte_detail.configure(text="")
            return
        photo = charger_image_depuis_source(modele, taille=(320, 220))
        if photo is not None:
            self._photo = photo
            self.image_detail.configure(image=photo, text="")
        else:
            self.image_detail.configure(image="", text="Aucune image disponible")
        stock = modele.stock.quantite_actuelle if modele.stock else 0
        cylindree = "-" if modele.type_moteur == "electrique" else f"{modele.cylindree_cc} cc"
        texte = (
            f"Marque: {modele.marque.nom if modele.marque else '-'}\n"
            f"Modele: {modele.nom_modele}\n"
            f"Type moteur: {TYPE_MOTEUR_LABELS.get(modele.type_moteur, modele.type_moteur)}\n"
            f"Cylindree: {cylindree}\n"
            f"Annee: {modele.annee}\n"
            f"Prix: {formater_fcfa(modele.prix_vente)}\n"
            f"Stock: {stock}\n"
            f"Seuil d'alerte: {modele.stock_seuil_alerte}\n"
            f"Description: {modele.description or '-'}"
        )
        self.texte_detail.configure(text=texte)

    def ouvrir_ajout(self) -> None:
        if not self.service.lister_marques():
            self.service.creer_marque("Honda", 10)
            self.service.session.commit()
        FenetreModeleMoto(self, self.service, self.actualiser, self.utilisateur_id)

    def ouvrir_modification(self) -> None:
        modele = self.modele_selectionne()
        if modele is None:
            messagebox.showinfo("Modification", "Veuillez selectionner un modele.")
            return
        FenetreModeleMoto(self, self.service, self.actualiser, self.utilisateur_id, modele=modele)

    def ouvrir_details_selection(self) -> None:
        modele = self.modele_selectionne()
        if modele is None:
            messagebox.showinfo("Details", "Veuillez selectionner un modele.")
            return
        FenetreDetailModele(self, modele)

    def supprimer_selection(self) -> None:
        modele = self.modele_selectionne()
        if modele is None:
            messagebox.showinfo("Suppression", "Veuillez selectionner un modele.")
            return
        if messagebox.askyesno("Confirmation", f"Supprimer {modele.nom_modele} ?"):
            self.service.supprimer_modele(modele, utilisateur_id=self.utilisateur_id)
            self.service.session.commit()
            self.actualiser()
