from __future__ import annotations

from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.constants import BOTH, END, LEFT, RIGHT, X

from infrastructure.modeles import ModeleMoto, Vente
from interface_graphique.utilitaires import formater_fcfa
from services.vente_service import VenteService


class FenetreVente(ttk.Toplevel):
    def __init__(self, master, service: VenteService, utilisateur_id: int | None, callback) -> None:
        super().__init__(master)
        self.service = service
        self.utilisateur_id = utilisateur_id
        self.callback = callback
        self.title("Nouvelle vente")
        self.geometry("920x760")
        self.minsize(920, 760)

        self.modeles = self.service.lister_modeles_vendables()
        self.modele_combo = ttk.Combobox(
            self,
            state="readonly",
            values=[f"{m.id} - {m.marque.nom if m.marque else ''} - {m.nom_modele}" for m in self.modeles],
        )

        self.quantite_var = ttk.IntVar(value=1)
        self.stock_disponible_var = ttk.StringVar(value="Stock disponible: -")
        self.paiement_var = ttk.StringVar(value="cash")
        self.prenom_var = ttk.StringVar()
        self.nom_var = ttk.StringVar()
        self.profession_var = ttk.StringVar()
        self.cnib_var = ttk.StringVar()
        self.secteur_var = ttk.StringVar()
        self.telephone_var = ttk.StringVar()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=BOTH, expand=True, padx=16, pady=16)

        self._construire_onglet_acheteur()
        self._construire_onglet_vente()

    def _champ(self, parent, label: str, variable) -> None:
        ttk.Label(parent, text=label).pack(anchor="w", pady=(0, 6))
        ttk.Entry(parent, textvariable=variable).pack(fill=X, pady=(0, 12))

    def _construire_onglet_acheteur(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Acheteur")
        cadre.columnconfigure(0, weight=1)
        cadre.columnconfigure(1, weight=1)

        gauche = ttk.Frame(cadre)
        gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        droite = ttk.Frame(cadre)
        droite.grid(row=0, column=1, sticky="nsew")

        self._champ(gauche, "Prenom", self.prenom_var)
        self._champ(gauche, "Nom", self.nom_var)
        self._champ(gauche, "Profession", self.profession_var)

        self._champ(droite, "Numéro CNIB", self.cnib_var)
        self._champ(droite, "Secteur", self.secteur_var)
        self._champ(droite, "Telephone", self.telephone_var)

    def _construire_onglet_vente(self) -> None:
        cadre = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(cadre, text="Vente")

        bloc = ttk.Labelframe(cadre, text="Selection de la moto", padding=16)
        bloc.pack(fill=X, pady=(0, 14))
        ttk.Label(bloc, text="Modele").pack(anchor="w", pady=(0, 6))
        self.combo_modele = ttk.Combobox(bloc, state="readonly", values=[f"{m.id} - {m.marque.nom if m.marque else ''} - {m.nom_modele}" for m in self.modeles])
        self.combo_modele.pack(fill=X, pady=(0, 12))
        ttk.Label(bloc, text="Quantite").pack(anchor="w", pady=(0, 6))
        ttk.Entry(bloc, textvariable=self.quantite_var).pack(fill=X, pady=(0, 4))
        ttk.Label(bloc, textvariable=self.stock_disponible_var, bootstyle="secondary").pack(anchor="w", pady=(0, 12))
        ttk.Label(bloc, text="Moyen de paiement").pack(anchor="w", pady=(0, 6))
        ttk.Combobox(bloc, textvariable=self.paiement_var, values=["cash", "carte", "mobile_money"], state="readonly").pack(fill=X)

        self.resume_label = ttk.Label(
            cadre,
            text="Aucun modele selectionne pour le moment.",
            justify="left",
        )
        self.resume_label.pack(fill=X, pady=(8, 14))

        self.combo_modele.bind("<<ComboboxSelected>>", lambda _evt: self.actualiser_resume())
        self.combo_modele.bind("<<ComboboxSelected>>", lambda _evt: self.actualiser_stock_disponible(), add="+")
        ttk.Button(cadre, text="Valider la vente", bootstyle="primary", command=self.valider).pack(anchor="e")
        self.actualiser_resume()
        self.actualiser_stock_disponible()

    def actualiser_resume(self) -> None:
        if not self.combo_modele.get():
            self.resume_label.configure(text="Selectionnez un modele pour voir son resume.")
            return
        modele_id = int(self.combo_modele.get().split(" - ")[0])
        modele = self.service.session.get(ModeleMoto, modele_id)
        if modele is None:
            return
        stock = modele.stock.quantite_actuelle if modele.stock else 0
        self.resume_label.configure(
            text=(
                f"Modele: {modele.marque.nom if modele.marque else ''} {modele.nom_modele}\n"
                f"Prix unitaire: {formater_fcfa(modele.prix_vente)}\n"
                f"Stock disponible: {stock}\n"
                f"Seuil d'alerte: {modele.stock_seuil_alerte}"
            )
        )

    def actualiser_stock_disponible(self) -> None:
        if not self.combo_modele.get():
            self.stock_disponible_var.set("Stock disponible: -")
            return
        try:
            modele_id = int(self.combo_modele.get().split(" - ")[0])
        except Exception:
            self.stock_disponible_var.set("Stock disponible: -")
            return
        modele = self.service.session.get(ModeleMoto, modele_id)
        if modele is None:
            self.stock_disponible_var.set("Stock disponible: -")
            return
        stock = modele.stock.quantite_actuelle if modele.stock else 0
        self.stock_disponible_var.set(f"Stock disponible: {stock}")

    def valider(self) -> None:
        if not self.combo_modele.get():
            messagebox.showerror("Validation", "Veuillez selectionner un modele.")
            return
        if not all([self.prenom_var.get().strip(), self.nom_var.get().strip(), self.cnib_var.get().strip()]):
            messagebox.showerror("Validation", "Le prenom, le nom et la CNIB sont obligatoires.")
            return
        modele_id = int(self.combo_modele.get().split(" - ")[0])
        try:
            self.service.creer_vente(
                utilisateur_id=self.utilisateur_id,
                lignes=[{"modele_id": modele_id, "quantite": int(self.quantite_var.get())}],
                moyen_paiement=self.paiement_var.get(),
                acheteur_donnees={
                    "prenom": self.prenom_var.get(),
                    "nom": self.nom_var.get(),
                    "profession": self.profession_var.get() or None,
                    "cnib": self.cnib_var.get(),
                    "secteur": self.secteur_var.get() or None,
                    "telephone": self.telephone_var.get() or None,
                },
            )
            self.service.session.commit()
            self.callback()
            self.destroy()
        except Exception as exc:
            self.service.session.rollback()
            messagebox.showerror("Erreur", str(exc))


class FenetreDetailVente(ttk.Toplevel):
    def __init__(self, master, vente: Vente) -> None:
        super().__init__(master)
        self.vente = vente
        self.title(f"Vente {vente.numero_vente}")
        self.geometry("640x460")

        cadre = ttk.Frame(self, padding=18)
        cadre.pack(fill=BOTH, expand=True)

        acheteur = vente.acheteur
        texte_acheteur = "Aucun acheteur lie" if acheteur is None else (
            f"Prenom: {acheteur.prenom}\nNom: {acheteur.nom}\nProfession: {acheteur.profession or '-'}\nCNIB: {acheteur.cnib}\nSecteur: {acheteur.secteur or '-'}"
        )

        bloc_acheteur = ttk.Labelframe(cadre, text="Acheteur", padding=12)
        bloc_acheteur.pack(fill=X, pady=(0, 12))
        ttk.Label(bloc_acheteur, text=texte_acheteur, justify="left").pack(anchor="w")

        bloc_vente = ttk.Labelframe(cadre, text="Vente", padding=12)
        bloc_vente.pack(fill=BOTH, expand=True)
        info = (
            f"Numero: {vente.numero_vente}\n"
            f"Date: {vente.date_vente.strftime('%Y-%m-%d %H:%M')}\n"
            f"Brut: {formater_fcfa(vente.total_brut)}\n"
            f"Net: {formater_fcfa(vente.total_net)}\n"
            f"Paiement: {vente.moyen_paiement or '-'}"
        )
        ttk.Label(bloc_vente, text=info, justify="left").pack(anchor="w", pady=(0, 10))
        lignes = "\n".join(
            [
                f"- {ligne.modele.nom_modele if ligne.modele else ''} x{ligne.quantite} = {formater_fcfa(ligne.montant_ligne)}"
                for ligne in vente.lignes
            ]
        )
        ttk.Label(bloc_vente, text=lignes or "Aucune ligne", justify="left").pack(anchor="w")


class VentesVue(ttk.Frame):
    def __init__(self, master, session, utilisateur_id: int | None = None) -> None:
        super().__init__(master, padding=20)
        self.session = session
        self.utilisateur_id = utilisateur_id
        self.service = VenteService(session)
        self._vente_selectionnee = None
        self.style = ttk.Style()
        self.style.configure("Ventes.Treeview", rowheight=34)
        self.construire()
        self.actualiser()

    def construire(self) -> None:
        barre = ttk.Frame(self)
        barre.pack(fill=X, pady=(0, 12))
        self.recherche_var = ttk.StringVar()
        champ = ttk.Entry(barre, textvariable=self.recherche_var, width=42)
        champ.pack(side=LEFT)
        champ.bind("<KeyRelease>", lambda _evt: self.actualiser())
        ttk.Button(barre, text="Nouvelle vente", bootstyle="primary", command=self.ouvrir_vente).pack(side=LEFT, padx=8)
        ttk.Button(barre, text="Actualiser", command=self.actualiser).pack(side=LEFT)
        ttk.Button(barre, text="Voir details", command=self.ouvrir_details).pack(side=RIGHT)

        corps = ttk.Frame(self)
        corps.pack(fill=BOTH, expand=True)

        gauche = ttk.Labelframe(corps, text="Historique des ventes", padding=10)
        gauche.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        colonnes = ("numero", "acheteur", "date", "net", "paiement")
        self.tree = ttk.Treeview(gauche, columns=colonnes, show="headings", height=18, style="Ventes.Treeview")
        titres = {
            "numero": "Numero",
            "acheteur": "Acheteur",
            "date": "Date",
            "net": "Net",
            "paiement": "Paiement",
        }
        for colonne in colonnes:
            self.tree.heading(colonne, text=titres[colonne])
            largeur = 180 if colonne == "acheteur" else 150
            self.tree.column(colonne, width=largeur, anchor="center", stretch=True)
        self.tree.pack(fill=BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _evt: self._mettre_en_memoire_selection())

        droite = ttk.Labelframe(corps, text="Resume vente", padding=14)
        droite.pack(side=RIGHT, fill=BOTH, expand=True)
        self.resume_label = ttk.Label(droite, text="Selectionnez une vente pour voir le detail.", justify="left")
        self.resume_label.pack(anchor="w")

    def actualiser(self) -> None:
        recherche = self.recherche_var.get().strip() or None
        ventes = self.service.lister_ventes(recherche)
        for ligne in self.tree.get_children():
            self.tree.delete(ligne)
        for vente in ventes:
            acheteur = vente.acheteur
            nom_acheteur = "Aucun" if acheteur is None else f"{acheteur.prenom} {acheteur.nom}"
            self.tree.insert(
                "",
                END,
                iid=str(vente.id),
                values=(
                    vente.numero_vente,
                    nom_acheteur,
                    vente.date_vente.strftime("%Y-%m-%d %H:%M"),
                    formater_fcfa(vente.total_net),
                    vente.moyen_paiement or "",
                ),
            )
        self._mettre_en_memoire_selection()

    def _mettre_en_memoire_selection(self) -> None:
        selection = self.tree.selection()
        if not selection:
            self._vente_selectionnee = None
            self.resume_label.configure(text="Selectionnez une vente pour voir le detail.")
            return
        identifiant = int(selection[0])
        self._vente_selectionnee = self.session.get(Vente, identifiant)
        vente = self._vente_selectionnee
        if vente is None:
            return
        acheteur = vente.acheteur
        texte = [
            f"Numero: {vente.numero_vente}",
            f"Date: {vente.date_vente.strftime('%Y-%m-%d %H:%M')}",
            f"Net: {formater_fcfa(vente.total_net)}",
            f"Paiement: {vente.moyen_paiement or '-'}",
        ]
        if acheteur:
            texte.extend(
                [
                    "",
                    f"Acheteur: {acheteur.prenom} {acheteur.nom}",
                    f"CNIB: {acheteur.cnib}",
                    f"Profession: {acheteur.profession or '-'}",
                    f"Secteur: {acheteur.secteur or '-'}",
                ]
            )
        self.resume_label.configure(text="\n".join(texte))

    def ouvrir_vente(self) -> None:
        FenetreVente(self, self.service, self.utilisateur_id, self.actualiser)

    def ouvrir_details(self) -> None:
        if self._vente_selectionnee is None:
            messagebox.showinfo("Details", "Veuillez selectionner une vente.")
            return
        FenetreDetailVente(self, self._vente_selectionnee)
