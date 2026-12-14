"""Point d'entrée du projet.

    python mod_main.py             pipeline complet : collecte, qualité, consolidation, chargement
    python mod_main.py consommer   lit les mesures publiées dans Kafka et les range dans MongoDB
    python mod_main.py aws         ETL sur AWS : S3, crawler Glue, Athena (session Learner Lab active)
"""

import argparse
import sys

from src import etl_aws
from src.flux import consommateur
from src.journal import configurer_journal
from src.pipeline import main as executer_pipeline


def main(arguments=None):
    """Lance la commande demandée et retourne son code de sortie."""
    analyseur = argparse.ArgumentParser(description="Observatoire Hydro-Québec")
    analyseur.add_argument(
        "commande", nargs="?", default="pipeline", choices=["pipeline", "consommer", "aws"],
        help="pipeline (par défaut), consommer ou aws",
    )
    commande = analyseur.parse_args(arguments).commande

    if commande == "consommer":
        configurer_journal()
        return consommateur.main()
    if commande == "aws":
        configurer_journal()
        return etl_aws.main()
    return executer_pipeline()


if __name__ == "__main__":
    sys.exit(main())
