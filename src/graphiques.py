import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans des fichiers, sans ouvrir de fenêtre

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from src.config import DOSSIER_CAPTURES


log = logging.getLogger(__name__)

BLEU, ORANGE, VERT, VIOLET, ROUGE = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#ec4647"
COULEURS_JOURS = [BLEU, ORANGE, VERT, VIOLET]
TEXTE, TEXTE_SECONDAIRE, GRIS = "#191919", "#666666", "#9c9c9c"

HEURES_PAR_JOUR = 24
HEURES_DE_NUIT = range(0, 5)  # de 0 h à 4 h : peu d'activité, la température pèse plus
POINTS_MINIMUM = 3
TROU_MINIMUM = pd.Timedelta(hours=1)

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": "#c8c8c8",
    "axes.labelcolor": TEXTE_SECONDAIRE,
    "xtick.color": TEXTE_SECONDAIRE,
    "ytick.color": TEXTE_SECONDAIRE,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#ececec",
    "axes.axisbelow": True,
})


def nom_du_jour(jour):
    """Retourne une date lisible en français, par exemple « jeudi 10 déc. »."""
    return f"{JOURS[jour.weekday()]} {jour.day} {MOIS[jour.month - 1]}"


def periode(df):
    """Retourne la période couverte, par exemple « 10 déc. au 14 déc. 2026 »."""
    debut, fin = df["date"].min(), df["date"].max()
    return f"{debut.day} {MOIS[debut.month - 1]} au {fin.day} {MOIS[fin.month - 1]} {fin.year}"


def nouvelle_figure(titre, sous_titre, hauteur=5.2):
    """Crée une figure avec un titre et un sous-titre alignés à gauche."""
    fig, ax = plt.subplots(figsize=(10, hauteur), dpi=160)
    fig.suptitle(titre, x=0.07, ha="left", fontsize=14, fontweight="bold", color=TEXTE)
    fig.text(0.07, 0.895, sous_titre, fontsize=10, color=TEXTE_SECONDAIRE)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda valeur, _: f"{valeur / 1000:.0f} k"))
    return fig, ax


def enregistrer(fig, dossier, nom):
    """Sauvegarde la figure en PNG, la ferme et retourne le chemin."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / nom
    fig.savefig(chemin)
    plt.close(fig)
    log.info("Graphique enregistré : %s", chemin.name)
    return chemin


def jours_complets(df, nombre=4):
    """Retourne les derniers jours qui ont leurs 24 heures, du plus ancien au plus récent."""
    heures_par_jour = df.groupby(df["date"].dt.normalize())["heure"].nunique()
    complets = heures_par_jour[heures_par_jour == HEURES_PAR_JOUR].index
    return list(complets[-nombre:])


def tracer_profil_horaire(df, dossier):
    """Une courbe par jour complet : la demande heure par heure."""
    jours = jours_complets(df)
    if not jours:
        log.warning("Profil horaire non tracé : aucun jour complet de 24 heures")
        return None

    fig, ax = nouvelle_figure(
        "La demande heure par heure, jour par jour",
        f"Demande horaire moyenne au Québec · {len(jours)} derniers jours complets · Hydro-Québec, données ouvertes",
    )
    for jour, couleur in zip(jours, COULEURS_JOURS):
        heures = df[df["date"].dt.normalize() == jour]
        ax.plot(heures["heure"], heures["demande_mw"], color=couleur, lw=2, label=nom_du_jour(jour))

    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f"{h} h" for h in range(0, 24, 2)])
    ax.set_xlim(-0.5, 23.5)
    ax.set_ylabel("Demande (MW)")
    ax.legend(frameon=False, loc="lower left", ncol=4, fontsize=10, bbox_to_anchor=(0, 1.0))
    fig.subplots_adjust(top=0.78, left=0.08, right=0.98, bottom=0.1)
    return enregistrer(fig, dossier, "profil-horaire.png")


def heures_de_nuit(df):
    """Garde les heures de nuit valides : pas d'anomalie et une température connue."""
    nuit = df[df["heure"].isin(HEURES_DE_NUIT) & ~df["anomalie"].astype(bool)]
    return nuit.dropna(subset=["temperature_c"])


def pente_temperature(nuit):
    """Retourne la pente de la droite de tendance : MW de demande par degré."""
    pente, _ = np.polyfit(nuit["temperature_c"], nuit["demande_mw"], 1)
    return float(pente)


def tracer_demande_temperature(df, dossier):
    """Nuage de points demande / température pour les heures de nuit, avec la droite de tendance."""
    nuit = heures_de_nuit(df)
    if len(nuit) < POINTS_MINIMUM or nuit["temperature_c"].nunique() < 2:
        log.warning("Graphique température non tracé : seulement %d heures de nuit utilisables", len(nuit))
        return None

    pente = pente_temperature(nuit)
    ordonnee = nuit["demande_mw"].mean() - pente * nuit["temperature_c"].mean()
    sens = "de moins" if pente < 0 else "de plus"

    fig, ax = nouvelle_figure(
        "La nuit, la température fait bouger la demande",
        f"Heures de 0 h à 4 h, {len(nuit)} heures, {periode(df)} · tendance indicative",
    )
    ax.scatter(nuit["temperature_c"], nuit["demande_mw"], s=60, color=BLEU, edgecolor="white", linewidth=1.5, zorder=3)

    x = np.linspace(nuit["temperature_c"].min(), nuit["temperature_c"].max(), 10)
    ax.plot(x, pente * x + ordonnee, color=GRIS, lw=1.5, ls="--", zorder=2)
    ax.text(0.98, 0.95, f"≈ {abs(pente):.0f} MW {sens} par degré", transform=ax.transAxes,
            ha="right", va="top", fontsize=10, color=TEXTE)

    ax.set_xlabel("Température à Montréal (°C)")
    ax.set_ylabel("Demande (MW)")
    fig.subplots_adjust(top=0.82, left=0.08, right=0.98, bottom=0.12)
    return enregistrer(fig, dossier, "demande-temperature.png")


def trous(df):
    """Retourne les paires (début, fin) des périodes où il manque plus d'une heure."""
    dates = df["date"].sort_values().reset_index(drop=True)
    ecarts = dates.diff()
    return [(dates[i - 1], dates[i]) for i in ecarts[ecarts > TROU_MINIMUM].index]


def tracer_chronologie(df, dossier):
    """Toute la série dans le temps : les trous sont grisés et les heures signalées en rouge."""
    if df.empty:
        log.warning("Chronologie non tracée : aucune donnée")
        return None

    df = df.sort_values("date")
    fig, ax = nouvelle_figure(
        "Le contrôle de qualité signale, il ne cache rien",
        f"Demande horaire, {periode(df)} · en gris : trous de collecte · en rouge : heures signalées",
        hauteur=4.6,
    )

    # Une coupure dans la ligne à chaque trou, pour ne pas relier deux mesures éloignées
    segment = (df["date"].diff() > TROU_MINIMUM).cumsum()
    for _, morceau in df.groupby(segment):
        ax.plot(morceau["date"], morceau["demande_mw"], color=BLEU, lw=2)

    for debut, fin in trous(df):
        ax.axvspan(debut, fin, color="#f1f1f1", zorder=0)

    signalees = df[df["anomalie"].astype(bool)]
    ax.plot(signalees["date"], signalees["demande_mw"], "o", ms=8, color=ROUGE, mec="white", mew=2, zorder=4)

    ax.set_ylabel("Demande (MW)")
    nb_jours = (df["date"].max() - df["date"].min()).days
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, nb_jours // 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    fig.subplots_adjust(top=0.80, left=0.08, right=0.98, bottom=0.1)
    return enregistrer(fig, dossier, "qualite-chronologie.png")


def generer_graphiques(df, dossier=DOSSIER_CAPTURES):
    """Redessine les graphiques de la documentation et retourne la liste des fichiers créés."""
    if df.empty:
        log.warning("Aucun graphique : le tableau final est vide")
        return []

    chemins = [trace(df, dossier) for trace in (tracer_profil_horaire, tracer_demande_temperature, tracer_chronologie)]
    return [chemin for chemin in chemins if chemin is not None]


if __name__ == "__main__":
    import sys

    from src.config import DOSSIER_PROCESSED
    from src.journal import configurer_journal

    configurer_journal()
    fichiers = sorted(DOSSIER_PROCESSED.glob("observatoire_*.csv"))
    if not fichiers:
        sys.exit("Aucun CSV dans data/processed : lancez d'abord python -m src.pipeline")

    tableau = pd.read_csv(fichiers[-1], parse_dates=["date"])
    for chemin in generer_graphiques(tableau):
        print(chemin)
