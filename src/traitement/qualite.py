import logging

import pandas as pd

from src.commun.config import SEUIL_VARIATION_MW


log = logging.getLogger(__name__)

INTERVALLE_NORMAL = pd.Timedelta(minutes=15)


def retirer_doublons(df):
    """Garde une seule mesure par date : la plus récente, collectée en dernier."""
    avant = len(df)
    df = df.drop_duplicates(subset="date", keep="last")

    if len(df) < avant:
        log.info("%d doublons de date retirés", avant - len(df))

    return df.reset_index(drop=True)


def formater_duree(duree):
    """Écrit une durée comme « 36 h 30 min », « 2 h » ou « 45 min »."""
    minutes = round(duree.total_seconds() / 60)
    heures, minutes = divmod(minutes, 60)
    if not heures:
        return f"{minutes} min"
    return f"{heures} h {minutes:02d} min" if minutes else f"{heures} h"


def signaler_trous(df):
    """Écrit un avertissement pour chaque interruption de plus de 15 minutes dans la série."""
    ecarts = df["date"].diff()
    trous = df[ecarts > INTERVALLE_NORMAL]

    for index, ligne in trous.iterrows():
        debut = df.loc[index - 1, "date"]
        log.warning(
            "Trou de %s dans les données : du %s au %s",
            formater_duree(ecarts[index]), debut.strftime("%d/%m à %H:%M"), ligne["date"].strftime("%d/%m à %H:%M"),
        )

    return len(trous)


def signaler_variations_brusques(df, seuil_mw=SEUIL_VARIATION_MW):
    """Ajoute les colonnes variation_mw et anomalie, sans supprimer aucune ligne."""
    df = df.copy()

    consecutives = df["date"].diff() == INTERVALLE_NORMAL
    df["variation_mw"] = df["demande_mw"].diff().where(consecutives)
    df["anomalie"] = df["variation_mw"].abs() > seuil_mw

    for _, ligne in df[df["anomalie"]].iterrows():
        log.warning(
            "Variation brusque de %+d MW le %s (seuil : %d MW)",
            ligne["variation_mw"], ligne["date"].strftime("%d/%m à %H:%M"), seuil_mw,
        )

    return df


def controler_qualite(df, seuil_mw=SEUIL_VARIATION_MW):
    """Trie, retire les doublons, signale les trous et les variations brusques."""
    df = retirer_doublons(df.sort_values("date"))
    signaler_trous(df)
    df = signaler_variations_brusques(df, seuil_mw)

    log.info("Contrôle de qualité : %d mesures, %d anomalies signalées", len(df), int(df["anomalie"].sum()))
    return df


if __name__ == "__main__":
    from src.commun.config import DOSSIER_RAW
    from src.commun.journal import configurer_journal
    from src.stockage.fichiers import lire_json
    from src.traitement.transformation import extraire_mesures, vers_dataframe

    configurer_journal()

    # On combine TOUS les fichiers bruts pour bâtir un historique
    fichiers = sorted(DOSSIER_RAW.glob("demande_*.json"))
    morceaux = [vers_dataframe(extraire_mesures(lire_json(fichier))) for fichier in fichiers]
    historique = controler_qualite(pd.concat(morceaux))

    print()
    print(f"{len(fichiers)} fichiers bruts combinés")
    print(f"Période : du {historique['date'].min():%d/%m %H:%M} au {historique['date'].max():%d/%m %H:%M}")
    print(f"Mesures uniques : {len(historique)}")
    print()
    print("Anomalies signalées :")
    print(historique[historique["anomalie"]][["date", "demande_mw", "variation_mw"]])