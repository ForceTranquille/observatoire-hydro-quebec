import logging

import pandas as pd


log = logging.getLogger(__name__)

MESURES_PAR_HEURE = 4


def demande_par_heure(df):
    """Regroupe les mesures de 15 minutes en moyennes horaires."""
    horaire = (
        df.groupby(df["date"].dt.floor("h"))
        .agg(
            demande_mw=("demande_mw", "mean"),
            nb_mesures=("demande_mw", "size"),
            anomalie=("anomalie", "any"),
        )
        .reset_index()
    )
    horaire["demande_mw"] = horaire["demande_mw"].round().astype("int64")

    incompletes = int((horaire["nb_mesures"] < MESURES_PAR_HEURE).sum())
    log.info("%d heures calculées à partir de %d mesures, dont %d incomplètes", len(horaire), len(df), incompletes)
    return horaire


def fusionner(demande_horaire, meteo):
    """Associe la demande et la température de la même heure. Seules les heures communes sont gardées."""
    meteo = meteo.assign(date=meteo["date"].astype(demande_horaire["date"].dtype))
    fusion = pd.merge(demande_horaire, meteo, on="date", how="inner")

    log.info(
        "Fusion : %d heures de demande, %d heures de météo, %d heures en commun",
        len(demande_horaire), len(meteo), len(fusion),
    )
    return fusion.sort_values("date").reset_index(drop=True)


def ajouter_taux_utilisation(df, capacite_mw):
    """Ajoute la part de la capacité installée utilisée par la demande, en pourcentage."""
    df = df.copy()
    df["taux_utilisation_pct"] = (df["demande_mw"] / capacite_mw * 100).round(1)
    return df