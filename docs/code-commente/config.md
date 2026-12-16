# `src/commun/config.py`

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 69 lignes · [ouvrir le fichier](https://github.com/ForceTranquille/observatoire-hydro-quebec/blob/main/src/commun/config.py)

Le fichier est présenté dans l'ordre, une unité à la fois : imports, constantes, puis chaque fonction. Sous chaque bloc de code, l'explication de chaque ligne, repérée par son numéro dans le fichier.

### Imports · lignes 1 à 4

```python
import os
from pathlib import Path

from dotenv import load_dotenv
```

- **1** · os permet de lire les variables d'environnement (POSTGRES\_PASSWORD, KAFKA\_SERVEURS…).
- **2** · Path, de pathlib, manipule les chemins de fichiers de la même façon sous Windows et sous Linux.
- **4** · load\_dotenv, de la bibliothèque python-dotenv, copie le contenu du fichier .env dans les variables d'environnement.

### Constantes et réglages · lignes 6 à 69

```python
# Source 1 : demande d'électricité (Hydro-Québec, données ouvertes)
URL_DEMANDE = "https://www.hydroquebec.com/data/documents-donnees/donnees-ouvertes/json/demande.json"

# Temps maximal d'attente d'une réponse, en secondes
TIMEOUT_SECONDES = 30

# Chemins du projet, calculés à partir de l'emplacement de ce fichier
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_RAW = RACINE / "data" / "raw"
DOSSIER_PROCESSED = RACINE / "data" / "processed"
DOSSIER_LOGS = RACINE / "logs"
DOSSIER_CAPTURES = RACINE / "docs" / "captures"

# Paramètres des bases de données : lus dans le fichier .env (jamais versionné),
# ou dans les variables d'environnement. Modèle à copier : .env.example
load_dotenv(RACINE / ".env")

# Persistance SQL : PostgreSQL, lancé dans Docker (docker-compose.yml)
POSTGRES = {
    "host": os.environ.get("POSTGRES_HOST", "localhost"),
    "port": int(os.environ.get("POSTGRES_PORT", "5432")),
    "dbname": os.environ.get("POSTGRES_DB", "observatoire_hydro_quebec"),
    "user": os.environ.get("POSTGRES_USER", "observatoire"),
    "password": os.environ.get("POSTGRES_PASSWORD"),
}

# Persistance NoSQL : MongoDB, lancé dans Docker (docker-compose.yml)
MONGODB_URI = os.environ.get("MONGODB_URI")
MONGODB_BASE = os.environ.get("MONGODB_BASE", "observatoire_hydro_quebec")

# Collecte en flux : Kafka, lancé dans Docker (docker-compose.yml)
KAFKA_SERVEURS = os.environ.get("KAFKA_SERVEURS")
SUJET_DEMANDE = "hydro-quebec.demande"
GROUPE_CONSOMMATEUR = "observatoire-hydro-quebec"

# ETL sur AWS (Learner Lab) : S3 en entrée, crawler Glue, Athena, S3 en sortie.
# Les identifiants AWS ne sont jamais ici : boto3 les lit dans le profil de l'utilisateur (~/.aws).
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
S3_ENTREE = os.environ.get("S3_ENTREE", "observatoire-hydro-quebec-input")
S3_SORTIE = os.environ.get("S3_SORTIE", "observatoire-hydro-quebec-output")
GLUE_BASE = "observatoire_hydro_quebec"
GLUE_CRAWLER = "observatoire-hydro-quebec-crawler"
GLUE_ROLE = os.environ.get("GLUE_ROLE", "LabRole")  # rôle IAM fourni par le Learner Lab

# Source 3 : météo horaire de Montréal (Open-Meteo, licence CC BY 4.0)
URL_METEO = "https://api.open-meteo.com/v1/forecast"
PARAMS_METEO = {
    "latitude": 45.50,
    "longitude": -73.57,
    "hourly": "temperature_2m",
    "past_days": 7,
    "forecast_days": 1,
    "timezone": "America/Toronto",
}

# Source 2 : centrales hydroélectriques du Québec (Wikipédia, licence CC BY-SA)
URL_CENTRALES = "https://fr.wikipedia.org/wiki/Liste_des_centrales_hydro%C3%A9lectriques_au_Qu%C3%A9bec"

# Identité envoyée aux sites web : un collecteur honnête dit qui il est
USER_AGENT = "observatoire-hydro-quebec/1.0 (projet etudiant; courriel de contact)"

# Contrôle de qualité : variation maximale jugée normale entre deux mesures de 15 minutes.
# Variations normales observées : jusqu'à 784 MW. Anomalie du 11/12 à 10 h 45 : -4 547 MW.
SEUIL_VARIATION_MW = 2000
```

- **6** · Commentaire : la première source de données.
- **7** · L'adresse du JSON public d'Hydro-Québec qui donne la demande d'électricité aux 15 minutes.
- **9** · Commentaire qui explique la constante suivante.
- **10** · Si un site ne répond pas en 30 secondes, la requête abandonne au lieu d'attendre pour toujours.
- **12** · Commentaire : les chemins sont calculés, jamais écrits en dur.
- **13** · \_\_file\_\_ est le chemin de commun/config.py ; resolve() le rend absolu ; parent remonte à src/, et parent encore à la racine du projet. Le projet fonctionne donc où qu'il soit copié.
- **14** · Le dossier de la zone brute : les JSON tels que reçus. L'opérateur / de Path assemble les morceaux du chemin.
- **15** · Le dossier des CSV consolidés.
- **16** · Le dossier du journal pipeline.log.
- **17** · Le dossier où les graphiques sont redessinés.
- **19 à 20** · Commentaire : les mots de passe ne sont jamais dans le code. Ils viennent du fichier .env, ignoré par Git, ou de l'environnement (Docker, Airflow).
- **21** · Charge le fichier .env de la racine. S'il n'existe pas, rien ne se passe et les valeurs par défaut s'appliquent.
- **23** · Commentaire : la base SQL.
- **24** · Un dictionnaire qui regroupe les paramètres de connexion à PostgreSQL, dans le format attendu par psycopg.
- **25** · L'adresse du serveur. os.environ.get lit la variable, et prend « localhost » si elle n'existe pas.
- **26** · Le port. Les variables d'environnement sont toujours du texte : int() le convertit en nombre.
- **27** · Le nom de la base de données.
- **28** · L'utilisateur PostgreSQL.
- **29** · Le mot de passe, sans valeur par défaut : s'il manque, il vaut None, et le pipeline saute l'écriture SQL au lieu de planter.
- **30** · Ferme le dictionnaire.
- **32** · Commentaire : la base NoSQL.
- **33** · L'adresse complète de MongoDB (utilisateur, mot de passe, serveur). None si elle n'est pas définie.
- **34** · Le nom de la base MongoDB.
- **36** · Commentaire : Kafka.
- **37** · L'adresse du courtier Kafka (localhost:9092 sous Windows, kafka:29092 entre conteneurs). None désactive Kafka.
- **38** · Le nom du sujet (topic) où sont publiées les mesures de demande.
- **39** · Le nom du groupe de consommateurs : Kafka retient où ce groupe s'est arrêté de lire (l'offset).
- **41 à 42** · Commentaire : les paramètres AWS. Les identifiants secrets ne sont jamais ici ; boto3 les lit lui-même dans ~/.aws/credentials.
- **43** · La région AWS du Learner Lab.
- **44** · Le bucket S3 d'entrée. Dans le .env, il vaut data-science-bucket--2ac21580, le bucket fourni par le lab.
- **45** · Le bucket S3 de sortie (glue-1950-bucket--2ac21580 dans le .env).
- **46** · Le nom de la base du catalogue Glue.
- **47** · Le nom du crawler Glue qui lit le CSV et crée la table.
- **48** · Le rôle IAM que Glue utilise pour lire S3. Le Learner Lab du cours demande gluelab, réglé dans le .env.
- **50** · Commentaire : la source météo et sa licence.
- **51** · L'adresse de l'API Open-Meteo.
- **52** · Les paramètres envoyés à l'API, dans un dictionnaire. requests les ajoutera à l'adresse (?latitude=…&longitude=…).
- **53** · Latitude de Montréal.
- **54** · Longitude de Montréal.
- **55** · On ne demande qu'une variable : la température à 2 mètres du sol, heure par heure.
- **56** · Les 7 jours passés…
- **57** · …et 1 jour de prévision.
- **58** · Indispensable : les heures sont rendues à l'heure du Québec. Sans ce paramètre, elles seraient en UTC, décalées de 5 heures par rapport à la demande.
- **59** · Ferme le dictionnaire.
- **61** · Commentaire : la source scrapée et sa licence.
- **62** · L'adresse de la page Wikipédia des centrales. Les accents y sont encodés (%C3%A9 = é).
- **64** · Commentaire : pourquoi le robot s'identifie.
- **65** · Le User-Agent envoyé à Wikipédia : le nom du projet et un moyen de contact (masqué sur cette page).
- **67 à 68** · Commentaire : d'où vient le seuil. Les variations normales observées vont jusqu'à 784 MW ; l'anomalie du 11 décembre fait -4 547 MW.
- **69** · Au-delà de 2 000 MW entre deux mesures de 15 minutes, la variation est signalée comme anomalie.
