"""Travail Airflow du cours : trois tâches en séquence, T1 → T2 → T3.

    T1  BashOperator    affiche « Démarrage de la collecte de données »
    T2  PythonOperator  imprimer() appelle collecter(), qui retourne « Travail terminée », puis l'affiche
    T3  BashOperator    affiche « Fin du traitement »

Ce DAG n'a pas d'horaire : on le lance avec le bouton ▶ de l'interface web, puis on valide
l'exécution des trois tâches dans la vue Graph et dans les journaux de chaque tâche.
"""

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG


def collecter():
    """Retourne le message de fin de la collecte."""
    return "Travail terminée"


def imprimer():
    """Appelle collecter(), affiche la chaîne reçue et la retourne (elle est gardée dans l'XCom de T2)."""
    message = collecter()
    print(message)
    return message


with DAG(
    dag_id="travail_airflow",
    description="Travail Airflow du cours 420-C71-BB : T1 → T2 → T3",
    schedule=None,  # lancement manuel seulement
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Toronto"),
    catchup=False,
    tags=["420-C71-BB", "exercice"],
    doc_md=__doc__,
) as dag_travail:

    tache1 = BashOperator(task_id="tache1_demarrage", bash_command='echo "Démarrage de la collecte de données"')
    tache2 = PythonOperator(task_id="tache2_imprimer", python_callable=imprimer)
    tache3 = BashOperator(task_id="tache3_fin", bash_command='echo "Fin du traitement"')

    # La séquence T1 - T2 - T3, écrite avec les deux méthodes vues en classe
    tache1.set_downstream(tache2)
    tache3.set_upstream(tache2)
