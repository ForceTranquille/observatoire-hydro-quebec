import logging

import pytest

from src.commun.journal import configurer_journal


@pytest.fixture
def journal_temporaire(tmp_path):
    """Configure le journal dans un dossier temporaire, puis remet tout en ordre."""
    configurer_journal(dossier=tmp_path, nom_fichier="test.log")
    yield tmp_path / "test.log"

    racine = logging.getLogger()
    for handler in list(racine.handlers):
        racine.removeHandler(handler)
        handler.close()


def test_cree_le_fichier_de_log(journal_temporaire):
    logging.getLogger("test").info("Bonjour")

    assert journal_temporaire.exists()


def test_le_message_et_son_niveau_sont_ecrits(journal_temporaire):
    logging.getLogger("src.test").info("Collecte réussie")

    contenu = journal_temporaire.read_text(encoding="utf-8")
    assert "INFO" in contenu
    assert "src.test" in contenu
    assert "Collecte réussie" in contenu


def test_les_details_techniques_de_kafka_sont_masques(journal_temporaire):
    logging.getLogger("kafka.net.manager").info("Attempting bootstrap")
    logging.getLogger("kafka.cluster").warning("Topic is not available")

    contenu = journal_temporaire.read_text(encoding="utf-8")
    assert "Attempting bootstrap" not in contenu
    assert "Topic is not available" in contenu


def test_la_console_peut_ne_montrer_que_les_avertissements(tmp_path, capsys):
    configurer_journal(dossier=tmp_path, nom_fichier="test.log", console=logging.WARNING)
    logging.getLogger("src.test").info("Détail technique")
    logging.getLogger("src.test").warning("Source indisponible")

    console = capsys.readouterr().err
    fichier = (tmp_path / "test.log").read_text(encoding="utf-8")
    assert "Détail technique" not in console
    assert "! Source indisponible" in console
    assert "Détail technique" in fichier  # le fichier garde tout

    racine = logging.getLogger()
    for handler in list(racine.handlers):
        racine.removeHandler(handler)
        handler.close()


def test_un_gestionnaire_de_console_peut_remplacer_la_sortie_standard(tmp_path):
    recus = []

    class Collecteur(logging.Handler):
        def emit(self, record):
            recus.append(record.getMessage())

    collecteur = Collecteur(logging.WARNING)
    configurer_journal(dossier=tmp_path, nom_fichier="test.log", sortie=collecteur)
    logging.getLogger("src.test").info("Détail technique")
    logging.getLogger("src.test").warning("Source indisponible")

    assert recus == ["Source indisponible"]
    assert "Détail technique" in (tmp_path / "test.log").read_text(encoding="utf-8")

    racine = logging.getLogger()
    for handler in list(racine.handlers):
        racine.removeHandler(handler)
        handler.close()
