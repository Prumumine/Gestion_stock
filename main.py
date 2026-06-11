from tkinter import Tk, messagebox

from interface_graphique.app import ApplicationGestionMotos


def main() -> None:
    try:
        application = ApplicationGestionMotos()
        application.executer()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        racine = Tk()
        racine.withdraw()
        messagebox.showerror(
            "Erreur de demarrage",
            f"L'application n'a pas pu se lancer.\n\nDetail: {exc}",
        )
        racine.destroy()


if __name__ == "__main__":
    main()
