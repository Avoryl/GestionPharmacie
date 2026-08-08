# GestionPharmacie

Bienvenue sur le projet GestionPharmacie, un système de gestion de stock et de vente pour les pharmacies développé avec Django.

## Table des matières

- [Description](#description)
- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Comptes de connexion (démo)](#comptes-de-connexion-démo)
- [Contribution](#contribution)
- [Licence](#licence)

## Description

GestionPharmacie est une application web conçue pour aider les pharmacies à gérer leurs stocks de médicaments et leurs ventes. Le projet est développé en utilisant le framework Django, ce qui permet une gestion efficace et sécurisée des données.

## Fonctionnalités

- Gestion des stocks de médicaments
- Suivi des ventes
- Gestion des utilisateurs
- Rapports et statistiques
- Interface utilisateur intuitive
- Gestion des rôles (gestionnaire stocks / gestionnaire ventes)
- Paramétrage (superuser) : ajouter/supprimer les gestionnaires et visualiser l’accès stocks + ventes

## Captures d'écran

- (voir images dans le dépôt)

## Installation

Pour installer et configurer le projet, suivez ces étapes :

1. Clonez le dépôt :
   ```bash
   git clone https://github.com/GoldenDev74/GestionPharmacie.git
   cd GestionPharmacie
   ```
2. Créez et activez un environnement virtuel :
    ```bash
    python -m venv env
    source env/bin/activate
    # Sur Windows, utilisez : env\Scripts\activate
    ```
3. Installez les dépendances :
    ```bash
    pip install -r requirements.txt
    ```
4. Appliquez les migrations :
   ```bash
   python manage.py migrate
   ```
5. Insérer des données dans la base de données :
   copier le contenu du fichier `backup.sql` dans votre outil (par ex. DbBrowser Sqlite) et exécuter les requêtes sur `db.sqlite3`.
6. Lancez le serveur de développement :
   ```bash
   python manage.py runserver
   ```

## Utilisation

1. Accédez à l'application en ouvrant votre navigateur et en allant à l'adresse :
   - `http://127.0.0.1:8000/`
2. Connectez-vous via :
   - `http://127.0.0.1:8000/login/`

## Comptes de connexion (démo)

Les rôles permettent d'accéder aux pages liées aux stocks et/ou aux ventes.

- **adminstocks**
  - rôle : `gestionnaire_stocks`
  - mot de passe : `Admin123!`

- **adminventes**
  - rôle : `gestionnaire_ventes`
  - mot de passe : `Admin123!`

> Remarque : le champ d'identifiant de la page login accepte `username`, `email` ou `téléphone`.

## Contribution

Nous apprécions les contributions de la communauté. Pour contribuer au projet, suivez ces étapes :

- Fork le dépôt.
- Créez une branche pour votre fonctionnalité (`git checkout -b feature/nouvelle-fonctionnalité`).
- Committez vos modifications (`git commit -am 'Ajout de la nouvelle fonctionnalité'`).
- Poussez vers la branche (`git push origin feature/nouvelle-fonctionnalité`).
- Ouvrez une Pull Request.

