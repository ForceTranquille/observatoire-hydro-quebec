"""DAG de l'Observatoire Hydro-Québec : le pipeline ETL orchestré par Airflow.

Airflow lit ce fichier pour connaître les tâches et leur ordre ; on ne le lance pas à la main.
Chaque tâche appelle une étape de src/orchestration/etapes.py.

    extraire ──► transformer ──► charger
       │             ├─────────► dessiner
       │             └─────────► publier_aws
       └──► diffuser ──► consommer

Le pipeline tourne toutes les six heures. La demande d'Hydro-Québec couvre déjà plusieurs
jours, et la liste des centrales change rarement : collecter plus souvent ne ferait que
solliciter les serveurs sans apporter de données nouvelles.
"""

from datetime import timedelta

import pendulum
from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException


# Les modules du projet sont importés dans les tâches, pas en haut du fichier : Airflow relit
# ce fichier toutes les 30 secondes environ, et charger pandas, Kafka ou boto3 à chaque lecture
# ralentirait tout l'ordonnanceur.

def sauter_si(rien_a_faire, raison):
    """Marque la tâche comme sautée (en rose dans Airflow) quand l'étape n'avait rien à faire."""
    if rien_a_faire:
        raise AirflowSkipException(raison)


@dag(
    dag_id="observatoire_hydro_quebec",
    description="Collecte, qualité, consolidation et chargement de la demande d'électricité au Québec",
    schedule="0 */6 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Toronto"),
    catchup=False,  # pas de rattrapage des exécutions manquées depuis le 1er décembre
    max_active_runs=1,  # deux collectes en même temps écriraient les mêmes fichiers
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["420-C71-BB", "etl", "hydro-quebec"],
    doc_md=__doc__,
)
def observatoire_hydro_quebec():

    @task
    def extraire():
        from src.orchestration import etapes
        etapes.extraire()

    @task
    def diffuser():
        from src.orchestration import etapes
        sauter_si(etapes.diffuser() is False, "Kafka n'est pas configuré")

    @task
    def consommer():
        from src.orchestration import etapes
        sauter_si(etapes.consommer() is False, "Kafka n'est pas configuré")

    @task
    def transformer():
        from src.orchestration import etapes
        return etapes.transformer()

    @task
    def charger(chemin_csv):
        from src.orchestration import etapes
        etapes.charger(chemin_csv)

    @task
    def dessiner(chemin_csv):
        from src.orchestration import etapes
        return etapes.dessiner(chemin_csv)

    # Pas de nouvel essai : un jeton Learner Lab expiré ne se répare pas tout seul en cinq minutes
    @task(retries=0)
    def publier_aws(chemin_csv):
        from src.orchestration import etapes
        sauter_si(etapes.publier_aws(chemin_csv) is False, "aucune session AWS Learner Lab ouverte")

    brut = extraire()
    chemin_csv = transformer()

    brut >> chemin_csv
    brut >> diffuser() >> consommer()
    charger(chemin_csv)
    dessiner(chemin_csv)
    publier_aws(chemin_csv)


dag_observatoire = observatoire_hydro_quebec()
