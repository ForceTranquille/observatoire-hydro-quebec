import logging

import requests

from src.config import URL_DEMANDE, TIMEOUT_SECONDES


log = logging.getLogger(__name__)


class ErreurCollecte(Exception):
    """Levée quand une source ne peut pas être récupérée correctement."""


def _erreur(message):
    """Écrit l'erreur dans le journal et retourne l'exception correspondante."""
    log.error(message)
    return ErreurCollecte(message)


def telecharger_demande(url=URL_DEMANDE, timeout=TIMEOUT_SECONDES):
    """Télécharge le JSON de la demande d'électricité et le retourne en dictionnaire."""
    log.info("Téléchargement de la demande : %s", url)

    # 1. Envoyer la requête
    try:
        reponse = requests.get(url, timeout=timeout)
    except requests.exceptions.Timeout as erreur:
        raise _erreur(f"Délai dépassé ({timeout} s) pour {url}") from erreur
    except requests.exceptions.RequestException as erreur:
        raise _erreur(f"Impossible de joindre {url} : {erreur}") from erreur

    # 2. Vérifier le code de statut HTTP
    if reponse.status_code != 200:
        raise _erreur(f"Réponse HTTP {reponse.status_code} pour {url}")

    # 3. Décoder le JSON
    try:
        donnees = reponse.json()
    except ValueError as erreur:
        raise _erreur("Le contenu reçu n'est pas du JSON valide") from erreur

    # 4. Vérifier que la structure attendue est là
    if "details" not in donnees:
        raise _erreur("La clé 'details' est absente du JSON reçu")

    log.info("Réponse reçue : %d créneaux", len(donnees["details"]))
    return donnees


if __name__ == "__main__":
    from src.journal import configurer_journal

    configurer_journal()
    donnees = telecharger_demande()
    print("Première mesure :", donnees["details"][0])