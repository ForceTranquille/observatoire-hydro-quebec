import logging

import pytest

from src.journal import configurer_journal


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