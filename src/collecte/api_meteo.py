import logging

import requests

from src.collecte.erreurs import journaliser_erreur
from src.commun.config import PARAMS_METEO, TIMEOUT_SECONDES, URL_METEO


log = logging.getLogger(__name__)


def telecharger_meteo(url=URL_METEO, params=PARAMS_METEO, timeout=TIMEOUT_SECONDES):
    """Télécharge la température horaire et retourne la réponse en dictionnaire."""
    log.info("Téléchargement de la météo : %s", url)

    # 1. Envoyer la requête, avec les paramètres
    try:
        reponse = requests.get(url, params=params, timeout=timeout)
    except requests.exceptions.Timeout as erreur:
        raise journaliser_erreur(log, f"Délai dépassé ({timeout} s) pour {url}") from erreur
    except requests.exceptions.RequestException as erreur:
        raise journaliser_erreur(log, f"Impossible de joindre {url} : {erreur}") from erreur

    # 2. Vérifier le code de statut HTTP
    if reponse.status_code != 200:
        raise journaliser_erreur(log, f"Réponse HTTP {reponse.status_code} pour {url}")

    # 3. Décoder le JSON
    try:
        donnees = reponse.json()
    except ValueError as erreur:
        raise journaliser_erreur(log, "Le contenu reçu n'est pas du JSON valide") from erreur

    # 4. Vérifier la structure : deux listes parallèles de même longueur
    horaire = donnees.get("hourly", {})
    if "time" not in horaire or "temperature_2m" not in horaire:
        raise journaliser_erreur(log, "Les listes 'hourly.time' et 'hourly.temperature_2m' sont absentes du JSON reçu")

    if len(horaire["time"]) != len(horaire["temperature_2m"]):
        raise journaliser_erreur(log, "Les listes d'heures et de températures n'ont pas la même longueur")

    log.info("Réponse reçue : %d heures", len(horaire["time"]))
    return donnees


if __name__ == "__main__":
    from src.commun.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_meteo()
    horaire = donnees["hourly"]
    for heure, temperature in list(zip(horaire["time"], horaire["temperature_2m"]))[:5]:
        print(heure, temperature, "°C")