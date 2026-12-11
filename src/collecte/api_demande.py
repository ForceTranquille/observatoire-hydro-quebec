import requests

from src.config import URL_DEMANDE, TIMEOUT_SECONDES


class ErreurCollecte(Exception):
    """Levée quand une source ne peut pas être récupérée correctement."""


def telecharger_demande(url=URL_DEMANDE, timeout=TIMEOUT_SECONDES):
    """Télécharge le JSON de la demande d'électricité et le retourne en dictionnaire."""

    # 1. Envoyer la requête
    try:
        reponse = requests.get(url, timeout=timeout)
    except requests.exceptions.Timeout as erreur:
        raise ErreurCollecte(f"Délai dépassé ({timeout} s) pour {url}") from erreur
    except requests.exceptions.RequestException as erreur:
        raise ErreurCollecte(f"Impossible de joindre {url} : {erreur}") from erreur

    # 2. Vérifier le code de statut HTTP
    if reponse.status_code != 200:
        raise ErreurCollecte(f"Réponse HTTP {reponse.status_code} pour {url}")

    # 3. Décoder le JSON
    try:
        donnees = reponse.json()
    except ValueError as erreur:
        raise ErreurCollecte("Le contenu reçu n'est pas du JSON valide") from erreur

    # 4. Vérifier que la structure attendue est là
    if "details" not in donnees:
        raise ErreurCollecte("La clé 'details' est absente du JSON reçu")

    return donnees


if __name__ == "__main__":
    donnees = telecharger_demande()
    print("Clés principales :", list(donnees.keys()))
    print("Nombre de créneaux :", len(donnees["details"]))
    print("Créneaux avec une valeur :", donnees["nbDateAvecData"])
    print("Première mesure :", donnees["details"][0])