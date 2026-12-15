class ErreurCollecte(Exception):
    """Levée quand une source ne peut pas être récupérée correctement."""


def journaliser_erreur(journal, message):
    """Écrit l'erreur dans le journal du module appelant et retourne l'ErreurCollecte à lever."""
    journal.error(message)
    return ErreurCollecte(message)
