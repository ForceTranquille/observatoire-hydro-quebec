from typing import NamedTuple


class Centrale(NamedTuple):
    """Une centrale hydroélectrique, telle que décrite dans le tableau de Wikipédia.

    Un NamedTuple est une classe immuable : une fois lue sur la page, une centrale ne change plus.
    """

    nom: str
    puissance_mw: float
    type: str = ""
    mise_en_service: str = ""
    region: str = ""

    def vers_dict(self):
        """Sérialise la centrale en dictionnaire, pour l'écrire dans un fichier JSON."""
        return self._asdict()

    @classmethod
    def depuis_dict(cls, donnees):
        """Désérialise une centrale lue dans un fichier JSON."""
        return cls(**donnees)


def capacite_totale(centrales):
    """Additionne la puissance installée d'une liste de centrales, en MW."""
    return sum(centrale.puissance_mw for centrale in centrales)
