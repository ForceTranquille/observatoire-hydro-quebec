"""Point d'entrée du projet.

    python mod_main.py             pipeline complet : collecte, qualité, consolidation, chargement
    python mod_main.py consommer   lit les mesures publiées dans Kafka et les range dans MongoDB
    python mod_main.py aws         ETL sur AWS : S3, crawler Glue, Athena (session Learner Lab active)
    python mod_main.py demarrer    tout démarrer : identifiants du lab, buckets, Docker, Airflow et le DAG
"""

import argparse
import sys

from src import demarrage
from src.cloud import etl_aws
from src.commun.journal import configurer_journal
from src.flux import consommateur
from src.pipeline import main as executer_pipeline


def main(arguments=None):
    """Lance la commande demandée et retourne son code de sortie."""
    analyseur = argparse.ArgumentParser(description="Observatoire Hydro-Québec")
    analyseur.add_argument(
        "commande", nargs="?", default="pipeline", choices=["pipeline", "consommer", "aws", "demarrer"],
        help="pipeline (par défaut), consommer, aws ou demarrer",
    )
    commande = analyseur.parse_args(arguments).commande

    if commande == "consommer":
        configurer_journal()
        return consommateur.main()
    if commande == "aws":
        configurer_journal()
        return etl_aws.main()
    if commande == "demarrer":
        configurer_journal()
        return demarrage.main()
    return executer_pipeline()


if __name__ == "__main__":
    sys.exit(main())
