"""Consommateur Kafka : lit les mesures du sujet et les range dans MongoDB.

Lancement : python mod_main.py consommer
Le consommateur lit tous les messages en attente, puis s'arrête après quelques secondes sans
nouveau message. Comme il fait partie d'un groupe, Kafka retient où il s'est arrêté (l'offset) :
le prochain lancement reprend au premier message non lu.
"""

import json
import logging

from kafka import KafkaConsumer
from kafka.errors import KafkaError
from pymongo.errors import PyMongoError

from src.commun.config import GROUPE_CONSOMMATEUR, KAFKA_SERVEURS, SUJET_DEMANDE
from src.stockage.bases import connecter_mongodb


log = logging.getLogger(__name__)

ATTENTE_MAX_MS = 10000  # arrêt après 10 s sans nouveau message
COLLECTION_FLUX = "demande_flux"


def creer_consommateur(serveurs=KAFKA_SERVEURS, sujet=SUJET_DEMANDE, groupe=GROUPE_CONSOMMATEUR):
    """Crée un consommateur qui lit le sujet depuis le premier message non traité du groupe."""
    return KafkaConsumer(
        sujet,
        bootstrap_servers=serveurs,
        group_id=groupe,
        auto_offset_reset="earliest",  # premier lancement : tout l'historique du sujet
        enable_auto_commit=False,  # l'offset n'avance qu'après l'écriture dans MongoDB
        key_deserializer=lambda cle: cle.decode("utf-8"),
        value_deserializer=lambda valeur: json.loads(valeur.decode("utf-8")),
        consumer_timeout_ms=ATTENTE_MAX_MS,
    )


def consommer(consommateur, base, collection=COLLECTION_FLUX):
    """Range chaque message dans MongoDB (un document par date) et retourne le nombre lu.

    L'offset est confirmé après chaque écriture : si le programme s'arrête en cours de route,
    le message est relu au prochain lancement. Comme l'écriture remplace le document de la même
    date, une relecture ne crée pas de doublon.
    """
    lus = 0

    for message in consommateur:
        document = {
            "_id": message.key,
            **message.value,
            "kafka": {"partition": message.partition, "offset": message.offset},
        }
        base[collection].replace_one({"_id": document["_id"]}, document, upsert=True)
        consommateur.commit()
        lus += 1

    log.info("Kafka : %d messages lus et rangés dans MongoDB (%s)", lus, collection)
    return lus


def main():
    """Lit le sujet de la demande et retourne un code de sortie : 0 si tout va bien, 1 sinon."""
    if not KAFKA_SERVEURS:
        log.error("Kafka : KAFKA_SERVEURS n'est pas défini dans .env")
        return 1

    base = connecter_mongodb()
    if base is None:
        return 1

    consommateur = None
    try:
        consommateur = creer_consommateur()
        consommer(consommateur, base)
        return 0
    except (KafkaError, PyMongoError) as erreur:
        log.error("Consommation impossible (%s)", erreur)
        return 1
    finally:
        if consommateur is not None:
            consommateur.close()
        base.client.close()
