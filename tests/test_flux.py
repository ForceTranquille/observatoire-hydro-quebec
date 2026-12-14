import logging
from collections import namedtuple

import mongomock
import pandas as pd
import pytest
from kafka.errors import KafkaTimeoutError

import mod_main
from src.flux import consommateur, producteur
from src.flux.consommateur import consommer
from src.flux.producteur import diffuser_demande, publier_demande, vers_messages


def demande():
    """Deux vraies mesures du 10 décembre 2026."""
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-12-10 00:00", "2026-12-10 00:15"]),
        "demande_mw": [23729.0, 23701.0],
    })


class FauxProducteur:
    """Imite KafkaProducer : garde les messages envoyés au lieu de les publier."""

    def __init__(self):
        self.envoyes = []
        self.vide = False
        self.ferme = False

    def send(self, sujet, key, value):
        self.envoyes.append((sujet, key, value))

    def flush(self):
        self.vide = True

    def close(self):
        self.ferme = True


Message = namedtuple("Message", "key value partition offset")


class FauxConsommateur:
    """Imite KafkaConsumer : rend une liste fixe de messages et compte les confirmations."""

    def __init__(self, messages):
        self.messages = messages
        self.confirmations = 0

    def __iter__(self):
        return iter(self.messages)

    def commit(self):
        self.confirmations += 1


def message(offset, date="2026-12-10T00:00:00", demande_mw=23729.0):
    return Message(date, {"date": date, "demande_mw": demande_mw, "source": "hydro-quebec"}, 0, offset)


# --- producteur ---

def test_vers_messages_utilise_la_date_comme_cle():
    cle, valeur = vers_messages(demande())[0]

    assert cle == "2026-12-10T00:00:00"
    assert valeur == {"date": "2026-12-10T00:00:00", "demande_mw": 23729.0, "source": "hydro-quebec"}


def test_publier_demande_envoie_chaque_mesure_puis_attend_la_confirmation():
    faux = FauxProducteur()

    assert publier_demande(demande(), faux, "sujet-test") == 2
    assert [envoi[:2] for envoi in faux.envoyes] == [
        ("sujet-test", "2026-12-10T00:00:00"),
        ("sujet-test", "2026-12-10T00:15:00"),
    ]
    assert faux.vide


def test_diffuser_demande_est_sautee_sans_kafka(caplog):
    caplog.set_level(logging.INFO)

    assert diffuser_demande(demande(), serveurs=None) == 0
    assert "KAFKA_SERVEURS n'est pas défini" in caplog.text


def test_diffuser_demande_publie_et_ferme_le_producteur(monkeypatch):
    faux = FauxProducteur()
    monkeypatch.setattr(producteur, "creer_producteur", lambda serveurs: faux)

    assert diffuser_demande(demande(), serveurs="localhost:9092") == 2
    assert faux.ferme


def test_une_panne_de_kafka_n_arrete_pas_le_pipeline(monkeypatch, caplog):
    def courtier_injoignable(serveurs):
        raise KafkaTimeoutError("Unable to bootstrap from localhost:9092")

    monkeypatch.setattr(producteur, "creer_producteur", courtier_injoignable)

    assert diffuser_demande(demande(), serveurs="localhost:9092") == 0
    assert "Kafka : publication impossible" in caplog.text


# --- consommateur ---

def test_consommer_range_chaque_message_dans_mongodb():
    base = mongomock.MongoClient()["test"]
    faux = FauxConsommateur([message(0), message(1, "2026-12-10T00:15:00", 23701.0)])

    assert consommer(faux, base) == 2

    document = base["demande_flux"].find_one({"_id": "2026-12-10T00:00:00"})
    assert document["demande_mw"] == 23729.0
    assert document["kafka"] == {"partition": 0, "offset": 0}


def test_un_message_relu_ne_cree_pas_de_doublon():
    base = mongomock.MongoClient()["test"]
    faux = FauxConsommateur([message(0), message(7, demande_mw=23800.0)])

    consommer(faux, base)

    assert base["demande_flux"].count_documents({}) == 1
    assert base["demande_flux"].find_one()["demande_mw"] == 23800.0


def test_l_offset_est_confirme_apres_chaque_ecriture():
    faux = FauxConsommateur([message(0), message(1, "2026-12-10T00:15:00")])

    consommer(faux, mongomock.MongoClient()["test"])

    assert faux.confirmations == 2


def test_main_refuse_de_demarrer_sans_kafka(monkeypatch, caplog):
    monkeypatch.setattr(consommateur, "KAFKA_SERVEURS", None)

    assert consommateur.main() == 1
    assert "KAFKA_SERVEURS n'est pas défini" in caplog.text


def test_main_refuse_de_demarrer_sans_mongodb(monkeypatch):
    monkeypatch.setattr(consommateur, "KAFKA_SERVEURS", "localhost:9092")
    monkeypatch.setattr(consommateur, "connecter_mongodb", lambda: None)

    assert consommateur.main() == 1


def test_main_retourne_1_si_le_courtier_est_injoignable(monkeypatch, caplog):
    def courtier_injoignable():
        raise KafkaTimeoutError("Unable to bootstrap from localhost:9092")

    monkeypatch.setattr(consommateur, "KAFKA_SERVEURS", "localhost:9092")
    monkeypatch.setattr(consommateur, "connecter_mongodb", lambda: mongomock.MongoClient()["test"])
    monkeypatch.setattr(consommateur, "creer_consommateur", courtier_injoignable)

    assert consommateur.main() == 1
    assert "Consommation impossible" in caplog.text


# --- mod_main ---

def test_mod_main_lance_le_pipeline_par_defaut(monkeypatch):
    monkeypatch.setattr(mod_main, "executer_pipeline", lambda: 0)
    monkeypatch.setattr(mod_main.consommateur, "main", lambda: pytest.fail("consommateur lancé"))

    assert mod_main.main([]) == 0


def test_mod_main_lance_le_consommateur(monkeypatch):
    monkeypatch.setattr(mod_main, "configurer_journal", lambda: None)
    monkeypatch.setattr(mod_main, "executer_pipeline", lambda: pytest.fail("pipeline lancé"))
    monkeypatch.setattr(mod_main.consommateur, "main", lambda: 0)

    assert mod_main.main(["consommer"]) == 0


def test_mod_main_lance_l_etl_aws(monkeypatch):
    monkeypatch.setattr(mod_main, "configurer_journal", lambda: None)
    monkeypatch.setattr(mod_main, "executer_pipeline", lambda: pytest.fail("pipeline lancé"))
    monkeypatch.setattr(mod_main.etl_aws, "main", lambda: 0)

    assert mod_main.main(["aws"]) == 0


def test_mod_main_refuse_une_commande_inconnue():
    with pytest.raises(SystemExit):
        mod_main.main(["supprimer"])
