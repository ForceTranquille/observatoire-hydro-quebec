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

# Source 3 : météo horaire de Montréal (Open-Meteo, licence CC BY 4.0)
URL_METEO = "https://api.open-meteo.com/v1/forecast"
PARAMS_METEO = {
    "latitude": 45.50,
    "longitude": -73.57,
    "hourly": "temperature_2m",
    "past_days": 1,
    "forecast_days": 1,
    "timezone": "America/Toronto",
}