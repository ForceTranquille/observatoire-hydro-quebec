import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans des fichiers, sans ouvrir de fenêtre

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.ticker import FuncFormatter

from src.commun.config import DOSSIER_CAPTURES


log = logging.getLogger(__name__)

BLEU, ORANGE, VERT, VIOLET, ROUGE = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#ec4647"
COULEURS_JOURS = [BLEU, ORANGE, VERT, VIOLET]
TEXTE, TEXTE_SECONDAIRE, GRIS = "#191919", "#666666", "#9c9c9c"

HEURES_PAR_JOUR = 24
HEURES_DE_NUIT = range(0, 5)  # de 0 h à 4 h : peu d'activité, la température pèse plus
POINTS_MINIMUM = 3
TROU_MINIMUM = pd.Timedelta(hours=1)

# Animations GIF du README : plus petites que les PNG pour rester légères sur GitHub
DPI_ANIMATION = 80
IMAGES_PAR_SECONDE = 12
PAUSE_FINALE_SECONDES = 4  # le graphique complet reste affiché avant que l'animation recommence
PAUSE_INITIALE_SECONDES = 1  # la première image est le graphique complet : un aperçu figé du GIF montre tout
ETAPES_MAX = 48
OPACITE_TRACE = 0.25  # trace pâle de la série complète, sous la courbe animée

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


def texte_periode(df):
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


def enregistrer_figure(fig, dossier, nom, nb_etapes=0, dessiner_etape=None):
    """Sauvegarde la figure en PNG, puis, si une étape de dessin est fournie, en GIF animé.

    Le PNG garde le graphique complet, pour le rapport. Le GIF le redessine pas à pas pour le README :
    dessiner_etape(nb_etapes_visibles) n'affiche que ces premières étapes. Le GIF s'ouvre sur le graphique complet
    (c'est l'image qu'un aperçu figé montre), le redessine pas à pas, puis le garde quelques secondes.
    """
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / nom
    fig.savefig(chemin)
    log.info("Graphique enregistré : %s", chemin.name)

    if dessiner_etape is not None and nb_etapes > 0:
        images = ([nb_etapes] * max(1, IMAGES_PAR_SECONDE * PAUSE_INITIALE_SECONDES)
                  + list(range(1, nb_etapes + 1))
                  + [nb_etapes] * (IMAGES_PAR_SECONDE * PAUSE_FINALE_SECONDES))
        animation = FuncAnimation(fig, dessiner_etape, frames=images, cache_frame_data=False)
        chemin_gif = chemin.with_suffix(".gif")
        animation.save(chemin_gif, writer=PillowWriter(fps=IMAGES_PAR_SECONDE), dpi=DPI_ANIMATION)
        log.info("Animation enregistrée : %s", chemin_gif.name)

    plt.close(fig)
    return chemin


def jours_complets(df, nombre=4):
    """Retourne les derniers jours qui ont leurs 24 heures, du plus ancien au plus récent."""
    heures_par_jour = df.groupby(df["date"].dt.normalize())["heure"].nunique()
    complets = heures_par_jour[heures_par_jour == HEURES_PAR_JOUR].index
    return list(complets[-nombre:])


def tracer_profil_horaire(df, dossier, animer=True):
    """Une courbe par jour complet : la demande heure par heure."""
    jours = jours_complets(df)
    if not jours:
        log.warning("Profil horaire non tracé : aucun jour complet de 24 heures")
        return None
    log.info("Profil horaire : %d jours complets (%s)", len(jours),
             ", ".join(j.strftime("%d/%m") for j in jours))

    fig, ax = nouvelle_figure(
        "La demande heure par heure, jour par jour",
        f"Demande horaire moyenne au Québec · {len(jours)} derniers jours complets · Hydro-Québec, données ouvertes",
    )
    courbes = []
    for jour, couleur in zip(jours, COULEURS_JOURS):
        heures = df[df["date"].dt.normalize() == jour].sort_values("heure")
        ax.plot(heures["heure"], heures["demande_mw"], color=couleur, lw=2, alpha=OPACITE_TRACE)
        (ligne,) = ax.plot(heures["heure"], heures["demande_mw"], color=couleur, lw=2, label=nom_du_jour(jour))
        courbes.append((ligne, heures["heure"].to_numpy(), heures["demande_mw"].to_numpy()))

    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f"{h} h" for h in range(0, 24, 2)])
    ax.set_xlim(-0.5, 23.5)
    ax.set_ylabel("Demande (MW)")
    ax.legend(frameon=False, loc="lower left", ncol=4, fontsize=10, bbox_to_anchor=(0, 1.0))
    fig.subplots_adjust(top=0.78, left=0.08, right=0.98, bottom=0.1)

    def dessiner_etape(nb_etapes_visibles):
        """Les courbes de tous les jours avancent ensemble, une heure à la fois."""
        for ligne, heures_du_jour, demandes_du_jour in courbes:
            ligne.set_data(heures_du_jour[:nb_etapes_visibles], demandes_du_jour[:nb_etapes_visibles])

    return enregistrer_figure(fig, dossier, "profil-horaire.png", HEURES_PAR_JOUR, dessiner_etape if animer else None)


def heures_de_nuit(df):
    """Garde les heures de nuit valides : pas d'anomalie et une température connue."""
    nuit = df[df["heure"].isin(HEURES_DE_NUIT) & ~df["anomalie"].astype(bool)]
    return nuit.dropna(subset=["temperature_c"])


def pente_temperature(nuit):
    """Retourne la pente de la droite de tendance : MW de demande par degré."""
    pente, _ = np.polyfit(nuit["temperature_c"], nuit["demande_mw"], 1)
    return float(pente)


def tracer_demande_temperature(df, dossier, animer=True):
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
        f"Heures de 0 h à 4 h, {len(nuit)} heures, {texte_periode(df)} · tendance indicative",
    )
    points = nuit.sort_values("date")[["temperature_c", "demande_mw"]].to_numpy()
    ax.scatter(points[:, 0], points[:, 1], s=60, color=BLEU, alpha=OPACITE_TRACE, linewidth=0, zorder=2)
    nuage = ax.scatter(points[:, 0], points[:, 1], s=60, color=BLEU, edgecolor="white", linewidth=1.5, zorder=3)

    temperatures = np.linspace(nuit["temperature_c"].min(), nuit["temperature_c"].max(), 10)
    (tendance,) = ax.plot(temperatures, pente * temperatures + ordonnee, color=GRIS, lw=1.5, ls="--", zorder=2)
    etiquette = ax.text(0.98, 0.95, f"≈ {abs(pente):.0f} MW {sens} par degré", transform=ax.transAxes,
                        ha="right", va="top", fontsize=10, color=TEXTE)

    ax.set_xlabel("Température à Montréal (°C)")
    ax.set_ylabel("Demande (MW)")
    fig.subplots_adjust(top=0.82, left=0.08, right=0.98, bottom=0.12)

    def dessiner_etape(nb_etapes_visibles):
        """Les heures de nuit apparaissent dans l'ordre du temps ; la tendance vient à la fin."""
        nuage.set_offsets(points[:nb_etapes_visibles])
        tendance.set_visible(nb_etapes_visibles == len(points))
        etiquette.set_visible(nb_etapes_visibles == len(points))

    return enregistrer_figure(fig, dossier, "demande-temperature.png", len(points), dessiner_etape if animer else None)


def tracer_chronologie(df, dossier, animer=True):
    """Toute la série dans le temps : la ligne s'interrompt aux trous et les heures signalées sont en rouge."""
    if df.empty:
        log.warning("Chronologie non tracée : aucune donnée")
        return None

    df = df.sort_values("date")
    fig, ax = nouvelle_figure(
        "Trous de collecte et mesures signalées par le contrôle de qualité",
        f"Demande horaire, {texte_periode(df)} · ligne coupée : trou de collecte · en rouge : heures signalées",
        hauteur=4.6,
    )

    # Une coupure dans la ligne à chaque trou, pour ne pas relier deux mesures éloignées
    segment = (df["date"].diff() > TROU_MINIMUM).cumsum()
    morceaux = []
    for _, morceau in df.groupby(segment):
        ax.plot(morceau["date"], morceau["demande_mw"], color=BLEU, lw=2, alpha=OPACITE_TRACE)
        (ligne,) = ax.plot(morceau["date"], morceau["demande_mw"], color=BLEU, lw=2)
        morceaux.append((ligne, morceau["date"], morceau["demande_mw"]))

    signalees = df[df["anomalie"].astype(bool)]
    (points_rouges,) = ax.plot(signalees["date"], signalees["demande_mw"], "o", ms=8, color=ROUGE, mec="white", mew=2,
                               zorder=4)

    ax.set_ylabel("Demande (MW)")
    nb_jours = (df["date"].max() - df["date"].min()).days
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, nb_jours // 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    fig.subplots_adjust(top=0.80, left=0.08, right=0.98, bottom=0.1)

    # La série avance dans le temps en ETAPES_MAX pas au plus, pour garder un GIF léger
    reperes = df["date"].iloc[np.linspace(0, len(df) - 1, min(len(df), ETAPES_MAX)).round().astype(int)].tolist()

    def dessiner_etape(nb_etapes_visibles):
        """La courbe se trace jusqu'au dernier repère affiché ; une heure signalée s'allume quand la courbe y arrive."""
        limite = reperes[nb_etapes_visibles - 1]
        for ligne, dates, demande in morceaux:
            visible = dates <= limite
            ligne.set_data(dates[visible], demande[visible])
        atteintes = signalees["date"] <= limite
        points_rouges.set_data(signalees["date"][atteintes], signalees["demande_mw"][atteintes])

    return enregistrer_figure(fig, dossier, "qualite-chronologie.png", len(reperes), dessiner_etape if animer else None)


def generer_graphiques(df, dossier=DOSSIER_CAPTURES, animer=True):
    """Redessine les graphiques de la documentation (PNG, et GIF animés si animer) ; retourne les PNG créés."""
    if df.empty:
        log.warning("Aucun graphique : le tableau final est vide")
        return []

    traces = (tracer_profil_horaire, tracer_demande_temperature, tracer_chronologie)
    chemins = [trace(df, dossier, animer) for trace in traces]
    return [chemin for chemin in chemins if chemin is not None]


if __name__ == "__main__":
    import sys

    from src.commun.config import DOSSIER_PROCESSED
    from src.commun.journal import configurer_journal

    configurer_journal()
    fichiers = sorted(DOSSIER_PROCESSED.glob("observatoire_*.csv"))
    if not fichiers:
        sys.exit("Aucun CSV dans data/processed : lancez d'abord python -m src.pipeline")

    tableau = pd.read_csv(fichiers[-1], parse_dates=["date"])
    for chemin in generer_graphiques(tableau):
        print(chemin)
