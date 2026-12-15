"""DAG de l'Observatoire Hydro-Québec : le pipeline ETL orchestré par Airflow.

Airflow lit ce fichier pour connaître les tâches et leur ordre ; on ne le lance pas à la main.
Les tâches sont des opérateurs, comme vu en classe : BashOperator pour une commande,
PythonOperator pour une fonction Python. Chaque fonction appelle une étape de etapes.py.

    debut ──► extraire ──► transformer ──► charger ─────┐
                 │             ├─────────► dessiner ────┼──► fin
                 │             └─────────► publier_aws ─┤
                 └──► diffuser ──► consommer ───────────┘

Le pipeline tourne toutes les six heures. La demande d'Hydro-Québec couvre déjà plusieurs
jours, et la liste des centrales change rarement : collecter plus souvent ne ferait que
solliciter les serveurs sans apporter de données nouvelles.
"""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG
from airflow.sdk.exceptions import AirflowSkipException


# --- Les fonctions appelées par les PythonOperator ---
# Les modules du projet sont importés dans les fonctions, pas en haut du fichier : Airflow relit
# ce fichier toutes les 30 secondes environ, et charger pandas, Kafka ou boto3 à chaque lecture
# ralentirait tout l'ordonnanceur.

def sauter_si(rien_a_faire, raison):
    """Marque la tâche comme sautée (en rose dans Airflow) quand l'étape n'avait rien à faire."""
    if rien_a_faire:
        raise AirflowSkipException(raison)


def extraire():
    from src.orchestration import etapes
    etapes.extraire()


def transformer():
    from src.orchestration import etapes
    return etapes.transformer()  # le chemin du CSV, transmis aux tâches suivantes par XCom


def charger(chemin_csv):
    from src.orchestration import etapes
    etapes.charger(chemin_csv)


def dessiner(chemin_csv):
    from src.orchestration import etapes
    return etapes.dessiner(chemin_csv)


def publier_aws(chemin_csv):
    from src.orchestration import etapes
    sauter_si(etapes.publier_aws(chemin_csv) is False, "aucune session AWS Learner Lab ouverte")


def diffuser():
    from src.orchestration import etapes
    sauter_si(etapes.diffuser() is False, "Kafka n'est pas configuré")


def consommer():
    from src.orchestration import etapes
    sauter_si(etapes.consommer() is False, "Kafka n'est pas configuré")


# Le chemin du CSV que la tâche transformer a retourné, relu dans son XCom au moment de l'exécution
CHEMIN_CSV = {"chemin_csv": "{{ ti.xcom_pull(task_ids='transformer') }}"}


# --- Le DAG ---

with DAG(
    dag_id="observatoire_hydro_quebec",
    description="Collecte, qualité, consolidation et chargement de la demande d'électricité au Québec",
    schedule="0 */6 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Toronto"),
    catchup=False,  # pas de rattrapage des exécutions manquées depuis le 1er décembre
    max_active_runs=1,  # deux collectes en même temps écriraient les mêmes fichiers
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["420-C71-BB", "etl", "hydro-quebec"],
    doc_md=__doc__,
) as dag_observatoire:

    debut = BashOperator(task_id="debut", bash_command='echo "Démarrage de la collecte de données"')

    tache_extraire = PythonOperator(task_id="extraire", python_callable=extraire)
    tache_transformer = PythonOperator(task_id="transformer", python_callable=transformer)
    tache_charger = PythonOperator(task_id="charger", python_callable=charger, op_kwargs=CHEMIN_CSV)
    tache_dessiner = PythonOperator(task_id="dessiner", python_callable=dessiner, op_kwargs=CHEMIN_CSV)
    # Pas de nouvel essai : un jeton Learner Lab expiré ne se répare pas tout seul en cinq minutes
    tache_publier_aws = PythonOperator(task_id="publier_aws", python_callable=publier_aws, op_kwargs=CHEMIN_CSV,
                                       retries=0)
    tache_diffuser = PythonOperator(task_id="diffuser", python_callable=diffuser)
    tache_consommer = PythonOperator(task_id="consommer", python_callable=consommer)

    # none_failed : la fin s'exécute même si Kafka ou AWS ont été sautés, mais pas si une tâche a échoué
    fin = BashOperator(task_id="fin", bash_command='echo "Fin du traitement"', trigger_rule="none_failed")

    # Les dépendances : l'opérateur >> se lit « puis »
    debut >> tache_extraire >> [tache_transformer, tache_diffuser]
    tache_transformer >> [tache_charger, tache_dessiner, tache_publier_aws]
    tache_diffuser >> tache_consommer
    [tache_charger, tache_dessiner, tache_publier_aws, tache_consommer] >> fin
