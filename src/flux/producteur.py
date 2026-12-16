"""Producteur Kafka : publie chaque mesure de demande dans un sujet (topic).

Hydro-Québec publie une nouvelle mesure toutes les 15 minutes : c'est un flux. Le producteur
l'envoie au courtier Kafka sans savoir qui la lira ; le consommateur la lira à son rythme.
C'est le découplage vu en classe.
"""

import json
import logging

from kafka import KafkaProducer
from kafka.errors import KafkaError

from src.commun.config import KAFKA_SERVEURS, SUJET_DEMANDE


log = logging.getLogger(__name__)

DELAI_MS = 5000  # au-delà, le courtier est jugé injoignable


def creer_producteur(serveurs=KAFKA_SERVEURS):
    """Crée un producteur qui envoie des clés texte et des valeurs JSON."""
    return KafkaProducer(
        bootstrap_servers=serveurs,
        key_serializer=lambda cle: cle.encode("utf-8"),
        value_serializer=lambda valeur: json.dumps(valeur, ensure_ascii=False).encode("utf-8"),
        acks="all",  # le message n'est confirmé qu'une fois écrit par le courtier
        bootstrap_timeout_ms=DELAI_MS,
        max_block_ms=DELAI_MS,
    )


def vers_messages(demande):
    """Transforme le DataFrame de demande en paires (clé, valeur) prêtes à publier.

    La clé est la date de la mesure : deux envois de la même mesure portent la même clé,
    ce qui permet au consommateur de les dédoublonner.
    """
    messages = []
    for ligne in demande[["date", "demande_mw"]].to_dict("records"):
        cle = ligne["date"].isoformat()
        messages.append((cle, {"date": cle, "demande_mw": float(ligne["demande_mw"]), "source": "hydro-quebec"}))
    return messages


def publier_demande(demande, producteur, sujet=SUJET_DEMANDE):
    """Envoie chaque mesure dans le sujet, attend la confirmation et retourne le nombre envoyé."""
    messages = vers_messages(demande)

    for cle, valeur in messages:
        producteur.send(sujet, key=cle, value=valeur)
    producteur.flush()

    log.info("Kafka : %d mesures publiées dans le sujet %s", len(messages), sujet)
    return len(messages)


def diffuser_demande(demande, serveurs=KAFKA_SERVEURS):
    """Publie la demande si Kafka est configuré ; une panne de Kafka n'arrête jamais le pipeline."""
    if not serveurs:
        log.info("Kafka : KAFKA_SERVEURS n'est pas défini, publication sautée")
        return 0

    producteur = None
    try:
        producteur = creer_producteur(serveurs)
        return publier_demande(demande, producteur)
    except KafkaError as erreur:
        log.error("Kafka : publication impossible (%s)", erreur)
        return 0
    finally:
        if producteur is not None:
            producteur.close()
