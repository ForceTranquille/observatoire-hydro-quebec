import os
from pathlib import Path

from dotenv import load_dotenv

# Source 1 : demande d'électricité (Hydro-Québec, données ouvertes)
URL_DEMANDE = "https://www.hydroquebec.com/data/documents-donnees/donnees-ouvertes/json/demande.json"

# Temps maximal d'attente d'une réponse, en secondes
TIMEOUT_SECONDES = 30

# Chemins du projet, calculés à partir de l'emplacement de ce fichier
RACINE = Path(__file__).resolve().parents[2]  # src/commun/config.py -> racine du projet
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
USER_AGENT = "observatoire-hydro-quebec/1.0 (projet etudiant; rabi.marhoum@outlook.com)"

# Contrôle de qualité : variation maximale jugée normale entre deux mesures de 15 minutes.
# Variations normales observées : jusqu'à 784 MW. Anomalie du 11/12 à 10 h 45 : -4 547 MW.
SEUIL_VARIATION_MW = 2000