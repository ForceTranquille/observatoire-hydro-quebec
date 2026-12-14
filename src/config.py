from pathlib import Path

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