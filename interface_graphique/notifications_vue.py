from __future__ import annotations

import ttkbootstrap as ttk
from tkinter import messagebox
from ttkbootstrap.constants import BOTH, END, LEFT, X

from services.notification_service import NotificationService


class NotificationsVue(ttk.Frame):
    def __init__(self, master, session, utilisateur_id: int | None = None) -> None:
        super().__init__(master, padding=20)
        self.session = session
        self.utilisateur_id = utilisateur_id
        self.service = NotificationService(session)
        self.notifications = []
        self.notification_selectionnee = None
        self.construire()
        self.actualiser()

    def construire(self) -> None:
        barre = ttk.Frame(self)
        barre.pack(fill=X, pady=(0, 12))
        ttk.Button(barre, text="Marquer comme lue", bootstyle="success", command=self.marquer_lue).pack(side=LEFT)
        ttk.Button(barre, text="Actualiser", command=self.actualiser).pack(side=LEFT, padx=8)

        corps = ttk.Frame(self)
        corps.pack(fill=BOTH, expand=True)

        gauche = ttk.Labelframe(corps, text="Notifications", padding=10)
        gauche.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        colonnes = ("titre", "type", "priorite", "date", "etat")
        self.tree = ttk.Treeview(gauche, columns=colonnes, show="headings", height=18)
        for colonne, label in {
            "titre": "Titre",
            "type": "Type",
            "priorite": "Priorite",
            "date": "Date",
            "etat": "Etat",
        }.items():
            self.tree.heading(colonne, text=label)
            self.tree.column(colonne, width=180, anchor="center")
        self.tree.pack(fill=BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _evt: self._mettre_en_memoire_selection())

        droite = ttk.Labelframe(corps, text="Détail", padding=14)
        droite.pack(side=LEFT, fill=BOTH, expand=True)
        self.detail_label = ttk.Label(droite, text="Selectionnez une notification.", justify="left")
        self.detail_label.pack(anchor="w")

    def actualiser(self) -> None:
        self.notifications = self.service.lister_toutes(self.utilisateur_id)
        for ligne in self.tree.get_children():
            self.tree.delete(ligne)
        for notification in self.notifications:
            self.tree.insert(
                "",
                END,
                iid=str(notification.id),
                values=(
                    notification.titre,
                    notification.type_notification,
                    notification.niveau_priorite,
                    notification.date_creation.strftime("%Y-%m-%d %H:%M"),
                    "non lue" if not notification.lue else "lue",
                ),
            )
        self._mettre_en_memoire_selection()

    def _mettre_en_memoire_selection(self) -> None:
        selection = self.tree.selection()
        if not selection:
            self.notification_selectionnee = None
            self.detail_label.configure(text="Selectionnez une notification.")
            return
        identifiant = int(selection[0])
        self.notification_selectionnee = self.service.obtenir(identifiant)
        if self.notification_selectionnee is None:
            return
        notification = self.notification_selectionnee
        self.detail_label.configure(
            text=(
                f"Titre: {notification.titre}\n"
                f"Type: {notification.type_notification}\n"
                f"Priorite: {notification.niveau_priorite}\n"
                f"Date: {notification.date_creation.strftime('%Y-%m-%d %H:%M')}\n\n"
                f"{notification.message}"
            )
        )

    def marquer_lue(self) -> None:
        if self.notification_selectionnee is None:
            messagebox.showinfo("Notifications", "Veuillez selectionner une notification.")
            return
        self.service.marquer_comme_lue(self.notification_selectionnee.id)
        self.session.commit()
        self.actualiser()

