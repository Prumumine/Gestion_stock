from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class ParametresApp:
    nom_application: str = "Gestion Stock Motos"
    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: str = os.getenv("DB_PORT", "5432")
    db_name: str = os.getenv("DB_DATABASE", "GestionMoto")
    db_user: str = os.getenv("DB_USERNAME", "postgres")
    db_password: str = os.getenv("DB_PASSWORD", "")
    db_driver: str = os.getenv("DB_CONNECTION", "postgresql")
    theme_clair: str = os.getenv("THEME_CLAIR", "flatly")
    theme_sombre: str = os.getenv("THEME_SOMBRE", "darkly")
    theme_par_defaut: str = os.getenv("THEME_PAR_DEFAUT", "flatly")
    dossier_ressources: Path = BASE_DIR / "ressources"
    dossier_images: Path = BASE_DIR / "ressources" / "images"

    @property
    def chaine_connexion(self) -> str:
        if self.db_driver in {"pgsql", "postgres", "postgresql"}:
            pilote = "postgresql+psycopg2"
        else:
            pilote = self.db_driver
        return (
            f"{pilote}://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


PARAMETRES = ParametresApp()
PARAMETRES.dossier_ressources.mkdir(parents=True, exist_ok=True)
PARAMETRES.dossier_images.mkdir(parents=True, exist_ok=True)
