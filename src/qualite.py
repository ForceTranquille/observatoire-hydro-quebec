import logging

from src.config import SEUIL_VARIATION_MW


log = logging.getLogger(__name__)


def retirer_doublons(df):
    """Garde une seule mesure par date : la plus récente, collectée en dernier."""
    avant = len(df)
    df = df.drop_duplicates(subset="date", keep="last")

    if len(df) < avant:
        log.info("%d doublons de date retirés", avant - len(df))

    return df.reset_index(drop=True)


def signaler_variations_brusques(df, seuil_mw=SEUIL_VARIATION_MW):
    """Ajoute les colonnes variation_mw et anomalie, sans supprimer aucune ligne."""
    df = df.copy()
    df["variation_mw"] = df["demande_mw"].diff()
    df["anomalie"] = df["variation_mw"].abs() > seuil_mw

    for _, ligne in df[df["anomalie"]].iterrows():
        log.warning(
            "Variation brusque de %+d MW le %s (seuil : %d MW)",
            ligne["variation_mw"], ligne["date"].strftime("%d/%m à %H:%M"), seuil_mw,
        )

    return df


def controler_qualite(df, seuil_mw=SEUIL_VARIATION_MW):
    """Trie, retire les doublons et signale les variations brusques."""
    df = retirer_doublons(df.sort_values("date"))
    df = signaler_variations_brusques(df, seuil_mw)

    log.info("Contrôle de qualité : %d mesures, %d anomalies signalées", len(df), int(df["anomalie"].sum()))
    return df


if __name__ == "__main__":
    import pandas as pd

    from src.config import DOSSIER_RAW
    from src.journal import configurer_journal
    from src.stockage import lire_json
    from src.transformation import extraire_mesures, vers_dataframe

    configurer_journal()

    # On combine TOUS les fichiers bruts pour bâtir un historique
    fichiers = sorted(DOSSIER_RAW.glob("demande_*.json"))
    morceaux = [vers_dataframe(extraire_mesures(lire_json(f))) for f in fichiers]
    historique = controler_qualite(pd.concat(morceaux))

    print()
    print(f"{len(fichiers)} fichiers bruts combinés")
    print(f"Période : du {historique['date'].min():%d/%m %H:%M} au {historique['date'].max():%d/%m %H:%M}")
    print(f"Mesures uniques : {len(historique)}")
    print()
    print("Anomalies signalées :")
    print(historique[historique["anomalie"]][["date", "demande_mw", "variation_mw"]])