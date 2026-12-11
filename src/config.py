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