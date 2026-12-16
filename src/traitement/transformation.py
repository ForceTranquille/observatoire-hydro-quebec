import logging
import pandas as pd

log = logging.getLogger(__name__)

COLONNES = ["date", "demande_mw"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def extraire_mesures(donnees):
    """Aplatit la liste 'details' et ne garde que les créneaux qui ont une valeur."""
    mesures = []

    for creneau in donnees["details"]:
        valeur = creneau.get("valeurs", {}).get("demandeTotal")

        if valeur is None:
            continue  # créneau futur, pas encore mesuré

        mesures.append({"date": creneau["date"], "demande_mw": valeur})

    ecartes = len(donnees["details"]) - len(mesures)
    log.info("%d mesures retenues, %d créneaux sans valeur écartés", len(mesures), ecartes)
    return mesures

def vers_dataframe(mesures):
    """Construit le DataFrame et donne à chaque colonne son vrai type."""
    df = pd.DataFrame(mesures, columns=COLONNES)

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%dT%H:%M:%S")
    df["demande_mw"] = df["demande_mw"].round().astype("int64")

    return df.sort_values("date").reset_index(drop=True)


def ajouter_colonnes_calendrier(df):
    """Ajoute les colonnes utiles à l'analyse : heure, jour et type de jour."""
    df = df.copy()

    numero_jour = df["date"].dt.day_of_week  # 0 = lundi ... 6 = dimanche

    df["heure"] = df["date"].dt.hour
    df["jour_semaine"] = numero_jour.map(dict(enumerate(JOURS)))
    df["type_jour"] = numero_jour.map(lambda n: "fin de semaine" if n >= 5 else "semaine")

    return df

def meteo_vers_dataframe(donnees):
    """Assemble les deux listes parallèles d'Open-Meteo en un DataFrame typé."""
    horaire = donnees["hourly"]

    df = pd.DataFrame({
        "date": horaire["time"],
        "temperature_c": horaire["temperature_2m"],
    })

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%dT%H:%M")

    avant = len(df)
    df = df.dropna(subset=["temperature_c"])
    log.info("%d heures de température retenues, %d sans valeur écartées", len(df), avant - len(df))

    return df.sort_values("date").reset_index(drop=True)

if __name__ == "__main__":
    from src.sortie.affichage import afficher_resume
    from src.commun.config import DOSSIER_RAW
    from src.stockage.fichiers import lire_json
    from src.commun.journal import configurer_journal

    configurer_journal()
    # On repart du dernier fichier brut, sans retélécharger
    fichier_recent = sorted(DOSSIER_RAW.glob("demande_*.json"))[-1]
    donnees = lire_json(fichier_recent)

    df = ajouter_colonnes_calendrier(vers_dataframe(extraire_mesures(donnees)))

    afficher_resume(df, fichier_recent.name, donnees["nbDateAvecData"])