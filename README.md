# Gestion Stock Motos

Application desktop Python pour la gestion du stock, des ventes, des notifications et du tableau de bord d'un magasin de motocyclettes.

## Demarrage

1. Creer et configurer la base PostgreSQL.
2. Renseigner le fichier `.env`.
3. Installer les dependances avec `pip install -r requirements.txt`.
4. Si tu repars de zero, lancer `python -m outils.reinitialiser_base`.
5. Lancer `python main.py`.

## Compte administrateur par defaut

- Email: `admin@moto.local`
- Mot de passe: `Admin123!`


## Structure

- `configuration`: parametres et variables d'environnement.
- `infrastructure`: connexion base de donnees et modeles SQLAlchemy.
- `services`: logique metier.
- `interface_graphique`: interface utilisateur.
- `seeders`: creation des donnees initiales.
