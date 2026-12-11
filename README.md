# Observatoire Hydro-Québec

Collecte, nettoyage et analyse de la demande d'électricité au Québec à partir des données ouvertes d'Hydro-Québec.

> **Question de recherche**
> Comment la demande d'électricité au Québec varie-t-elle selon l'heure de la journée ?

Projet réalisé dans le cadre du cours **420-C71-BB – Collecte de données**, Collège de Bois-de-Boulogne.

---

## Table des matières

1. [Contexte](#1-contexte)
2. [Sources de données](#2-sources-de-données)
3. [Structure de la source principale](#3-structure-de-la-source-principale)
4. [Architecture du projet](#4-architecture-du-projet)
5. [Workflow du pipeline](#5-workflow-du-pipeline)
6. [Installation](#6-installation)
7. [Utilisation](#7-utilisation)
8. [Description des modules](#8-description-des-modules)
9. [Dictionnaire de données](#9-dictionnaire-de-données)
10. [Qualité des données](#10-qualité-des-données)
11. [Tests](#11-tests)
12. [Éthique et conditions d'utilisation](#12-éthique-et-conditions-dutilisation)
13. [Avancement](#13-avancement)
14. [Pistes d'évolution](#14-pistes-dévolution)
15. [Auteur](#15-auteur)

---

## 1. Contexte

Le Québec consomme beaucoup d'électricité en hiver, surtout à cause du chauffage. Hydro-Québec doit ajuster sa production en temps réel pour répondre à la demande, et ce sont les heures de pointe qui coûtent le plus cher au réseau.

Comprendre **quand** la demande monte et redescend au cours d'une journée permet de :

- repérer les pointes du matin et de fin de journée ;
- comparer les jours de semaine et les fins de semaine ;
- préparer une base de données propre pour un futur modèle de prévision.

Ce projet se concentre sur la **collecte** et la **préparation** des données. L'analyse prédictive n'en fait pas partie.

---

## 2. Sources de données

| # | Source | Méthode | Format | Mise à jour |
|---|--------|---------|--------|-------------|
| 1 | Demande d'électricité au Québec (Hydro-Québec) | Appel d'API (requête HTTP) | JSON | Aux 15 minutes |
| 2 | *À déterminer* | Web scraping (BeautifulSoup) | HTML | *À préciser* |

**Source 1**

```
https://www.hydroquebec.com/data/documents-donnees/donnees-ouvertes/json/demande.json
```

Le fichier couvre une fenêtre d'environ 48 heures : la veille et la journée en cours. Pour bâtir un historique, le pipeline doit donc être exécuté régulièrement, et chaque collecte est conservée.

**Source 2**

La deuxième source sera choisie à l'étape 8. Elle doit être une page HTML publique, autorisée par le fichier `robots.txt` du site, et apporter une information qui complète la demande.

---

## 3. Structure de la source principale

Avant d'écrire le code, la source a été examinée dans le navigateur. Voici sa structure, simplifiée :

```json
{
  "dateStart": "2026-12-10T00:00:00",
  "dateEnd": "2026-12-12T00:00:00",
  "recentHour": "2026-12-11T00:30:00",
  "indexDonneePlusRecent": 98,
  "nbDateAvecData": 99,
  "details": [
    {
      "date": "2026-12-10T00:00:00",
      "valeurs": { "demandeTotal": 24015 }
    },
    {
      "date": "2026-12-11T00:45:00",
      "valeurs": { }
    }
  ]
}
```

Ce qu'il faut retenir :

- La racine est un **objet**. Les mesures sont dans la liste `details`.
- Chaque mesure contient une `date` et un sous-objet `valeurs`. La demande se lit donc sur deux niveaux : `details[i]["valeurs"]["demandeTotal"]`.
- Les dates sont au format **ISO 8601**, sans fuseau horaire : il s'agit de l'heure locale du Québec.
- Les créneaux qui suivent `recentHour` sont présents, mais `valeurs` y est **vide**. Ce sont des mesures à venir, qu'il faut écarter.
- `nbDateAvecData` indique combien de mesures sont réellement remplies. Ce nombre sert de contrôle après le nettoyage.

---

## 4. Architecture du projet

```
observatoire-hydro-quebec/
│
├── data/
│   ├── raw/                  # Fichiers bruts, tels que reçus des sources
│   └── processed/            # Données nettoyées, prêtes pour l'analyse
│
├── docs/                     # Diagrammes, notes, rapport
│
├── src/
│   ├── __init__.py
│   ├── config.py             # URL, chemins et paramètres centralisés
│   ├── collecte/
│   │   ├── __init__.py
│   │   ├── api_demande.py    # Source 1 : téléchargement du JSON
│   │   └── scraping.py       # Source 2 : extraction HTML
│   ├── stockage.py           # Sauvegarde et lecture des fichiers
│   ├── transformation.py     # JSON → DataFrame, nettoyage, enrichissement
│   └── pipeline.py           # Point d'entrée : enchaîne toutes les étapes
│
├── tests/
│   ├── test_api_demande.py
│   ├── test_scraping.py
│   ├── test_stockage.py
│   └── test_transformation.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

**Principe de conception :** chaque module a une seule responsabilité. La collecte ne nettoie pas, la transformation ne télécharge rien, et le pipeline se contente d'appeler les fonctions dans le bon ordre. On peut ainsi tester, comprendre et remplacer chaque pièce séparément.

---

## 5. Workflow du pipeline

```mermaid
flowchart TD
    A([Début]) --> B[Lire la configuration]
    B --> C[Source 1 : appel HTTP du JSON]
    C --> D{Réponse 200 ?}
    D -- Non --> E[Journaliser l'erreur et arrêter]
    D -- Oui --> F[Sauvegarder le brut dans data/raw]
    F --> G[Extraire la liste details]
    G --> H[Écarter les créneaux sans valeur]
    H --> I[Convertir en DataFrame]
    I --> J[Typer les colonnes : date, entier]
    J --> K[Ajouter heure, jour, type de jour]
    K --> L[Source 2 : scraping HTML]
    L --> M[Fusionner les deux sources]
    M --> N[Contrôles de qualité]
    N --> O[Sauvegarder dans data/processed]
    O --> P([Fin])
```

En résumé, chaque exécution passe par cinq phases :

```
COLLECTE  →  STOCKAGE BRUT  →  TRANSFORMATION  →  CONTRÔLE  →  STOCKAGE FINAL
```

---

## 6. Installation

**Prérequis :** Python 3.12 ou plus récent, et Git.

```cmd
git clone https://github.com/ForceTranquille/observatoire-hydro-quebec.git
cd observatoire-hydro-quebec

python -m venv .venv
.venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Sous macOS ou Linux, l'activation se fait avec `source .venv/bin/activate`.

| Librairie | Rôle dans le projet |
|-----------|---------------------|
| `requests` | Appels HTTP vers l'API et les pages web |
| `beautifulsoup4` | Extraction des données HTML |
| `pandas` | Construction et manipulation des DataFrames |
| `pdfplumber` | Lecture de tableaux dans des documents PDF, au besoin |
| `pytest` | Tests unitaires |

---

## 7. Utilisation

Une fois l'environnement activé, depuis la racine du projet :

```cmd
python -m src.pipeline
```

Le pipeline :

1. télécharge la demande d'électricité ;
2. enregistre le fichier brut dans `data/raw/`, avec la date et l'heure de collecte dans le nom ;
3. produit un fichier nettoyé dans `data/processed/`.

Exemples de noms de fichiers :

```
data/raw/demande_20261211_0050.json
data/processed/demande_20261211_0050.csv
```

Les dossiers `data/raw/` et `data/processed/` sont créés automatiquement s'ils n'existent pas.

---

## 8. Description des modules

### `config.py`
Regroupe au même endroit tout ce qui peut changer : les URL des sources, les chemins des dossiers et le délai d'attente des requêtes. Si Hydro-Québec déplace son fichier, une seule ligne est à modifier.

### `collecte/api_demande.py`
| Fonction | Rôle | Retour |
|----------|------|--------|
| `telecharger_demande(url, timeout)` | Envoie la requête HTTP, vérifie le code de statut et décode le JSON | `dict` |

Cas gérés : délai dépassé, code HTTP différent de 200, contenu qui n'est pas du JSON valide.

### `collecte/scraping.py`
| Fonction | Rôle | Retour |
|----------|------|--------|
| `telecharger_page(url)` | Récupère le HTML de la page | `str` |
| `extraire_donnees(html)` | Repère et extrait les éléments utiles avec BeautifulSoup | `list[dict]` |

### `stockage.py`
| Fonction | Rôle | Retour |
|----------|------|--------|
| `sauvegarder_json(donnees, dossier, prefixe)` | Écrit le brut avec un horodatage dans le nom | chemin du fichier |
| `sauvegarder_csv(df, dossier, prefixe)` | Écrit le DataFrame final | chemin du fichier |

### `transformation.py`
| Fonction | Rôle | Retour |
|----------|------|--------|
| `extraire_mesures(donnees)` | Parcourt `details` et ne garde que les créneaux avec une valeur | `list[dict]` |
| `vers_dataframe(mesures)` | Construit le DataFrame et type les colonnes | `DataFrame` |
| `enrichir(df)` | Ajoute l'heure, le jour de la semaine et le type de jour | `DataFrame` |
| `controler_qualite(df)` | Vérifie les doublons, les valeurs manquantes et les valeurs aberrantes | `DataFrame` |

### `pipeline.py`
Le chef d'orchestre. Il appelle les fonctions des autres modules dans l'ordre du workflow et affiche un résumé à la fin : nombre de mesures collectées, période couverte et fichiers produits.

---

## 9. Dictionnaire de données

Colonnes du fichier final dans `data/processed/` :

| Colonne | Type | Description | Exemple |
|---------|------|-------------|---------|
| `date` | datetime | Date et heure de la mesure, heure du Québec | `2026-12-10 07:15:00` |
| `demande_mw` | entier | Demande totale d'électricité, en mégawatts | `28300` |
| `heure` | entier | Heure de la journée, de 0 à 23 | `7` |
| `jour_semaine` | texte | Nom du jour | `jeudi` |
| `type_jour` | texte | `semaine` ou `fin de semaine` | `semaine` |
| `date_collecte` | datetime | Moment où la donnée a été récupérée | `2026-12-11 00:50:00` |

Les colonnes de la source 2 seront ajoutées à l'étape 8.

---

## 10. Qualité des données

| Problème observé | Traitement |
|------------------|------------|
| Créneaux futurs avec `valeurs` vide | Écartés lors de l'extraction |
| Fenêtre de 48 h seulement | Collectes répétées, chaque fichier brut est conservé |
| Mesures en double entre deux collectes | Suppression des doublons sur la colonne `date` |
| Date sans fuseau horaire | Interprétée comme l'heure locale du Québec et documentée |
| Valeur aberrante possible (0, négative) | Signalée par `controler_qualite` |

Contrôle de cohérence : après le nettoyage, le nombre de lignes doit correspondre au champ `nbDateAvecData` du fichier source.

---

## 11. Tests

Chaque fonction est accompagnée de tests unitaires. Les tests de collecte n'appellent pas le vrai site : ils utilisent de petits échantillons de JSON et de HTML, ce qui les rend rapides et reproductibles.

```cmd
pytest -v
```

Exemples de cas vérifiés :

- un créneau avec `valeurs` vide est bien ignoré ;
- le DataFrame contient les bonnes colonnes et les bons types ;
- une réponse HTTP 404 déclenche une erreur claire ;
- les fichiers sont créés au bon endroit, avec le bon nom.

---

## 12. Éthique et conditions d'utilisation

- Les données d'Hydro-Québec sont publiées sous licence **Creative Commons CC BY-NC 4.0** : utilisation permise avec mention de la source, sans usage commercial.
- Les données sont brutes, fournies sans garantie de qualité, et peuvent changer sans préavis.
- Avant tout scraping, le fichier `robots.txt` du site est consulté et respecté.
- Les requêtes sont espacées pour ne pas surcharger les serveurs.
- Aucune donnée personnelle n'est collectée.

**Citation de la source :**
Hydro-Québec, *Demande d'électricité au Québec*, données ouvertes, https://www.hydroquebec.com/documents-donnees/donnees-ouvertes/

---

## 13. Avancement

- [x] Étape 1 – Structure des dossiers
- [x] Étape 2 – Environnement virtuel
- [x] Étape 3 – Dépendances, `.gitignore` et dépôt Git
- [x] Étape 4 – Analyse de la structure de la source
- [ ] Étape 5 – Téléchargement du JSON (`api_demande.py`)
- [ ] Étape 6 – Sauvegarde du brut (`stockage.py`)
- [ ] Étape 7 – Transformation en DataFrame (`transformation.py`)
- [ ] Étape 8 – Deuxième source par scraping (`scraping.py`)
- [ ] Étape 9 – Fusion, contrôles de qualité et sauvegarde finale
- [ ] Étape 10 – Pipeline complet (`pipeline.py`)
- [ ] Tests unitaires pour chaque module

---

## 14. Pistes d'évolution

- Planifier la collecte automatique aux 15 minutes pour bâtir un historique de plusieurs mois.
- Ajouter la météo, puisque la température explique une grande partie de la demande en hiver.
- Diffuser les données en continu avec Kafka et les stocker dans le nuage (AWS S3).
- Mettre en place une chaîne d'intégration continue qui lance les tests à chaque push.
- Utiliser l'historique comme base d'un modèle de prévision de la demande.

---

## 15. Auteur

**Rabi**
AEC Spécialiste en IA – Collège de Bois-de-Boulogne
Cours 420-C71-BB – Collecte de données
