"""Affichage du pipeline dans la console, avec rich : étapes, lignes OK / WARN / ERR et tableaux de résultats."""
import logging
from collections import Counter
from collections.abc import Iterable
from rich.text import Text
import pandas as pd
from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from src import __version__

# Une seule console pour tout le programme : elle écrit dans sys.stdout au moment de l'appel
console = Console(highlight=False)

# Nombre de lignes affichées par statut (OK, WARN, ERR), pour le bilan de fin d'exécution
compteur: Counter[str] = Counter()

LARGEUR_BARRE = 30
LARGEUR_LIBELLE = 30
STYLES = {"OK": "bold green", "WARN": "bold yellow", "ERR": "bold red"}


def formater_mw(valeur: float) -> str:
    """Formate un nombre de mégawatts avec une espace comme séparateur de milliers."""
    return f"{round(valeur):,} MW".replace(",", " ")


def formater_nombre(valeur: float) -> str:
    """Formate un entier avec une espace comme séparateur de milliers."""
    return f"{round(valeur):,}".replace(",", " ")


def longueur_barre(valeur: float, minimum: float, maximum: float) -> str:
    """Barre proportionnelle à la position de la valeur entre le minimum et le maximum."""
    if maximum == minimum:
        return "█" * LARGEUR_BARRE
    proportion = (valeur - minimum) / (maximum - minimum)
    return "█" * (1 + round(proportion * (LARGEUR_BARRE - 1)))


def afficher_entete() -> None:
    """Affiche le bandeau du programme, avec sa version et la pile technique."""
    bandeau = Text.from_markup(
        f"[bold]OBSERVATOIRE HYDRO-QUÉBEC[/]  v{__version__}\n"
        "Demande d'électricité, météo et centrales hydroélectriques\n"
        "API · scraping · Kafka · PostgreSQL · MongoDB · Airflow · Docker · AWS\n"
                "[dim]pandas · BeautifulSoup · Matplotlib[/]",
        justify="center",
    )
    console.print(Panel.fit(bandeau, box=box.ROUNDED, padding=(0, 2)))


def afficher_section(numero: int, total: int, nom: str) -> None:
    """Ouvre une étape du pipeline : [2/6] Nom. Ses lignes OK, WARN ou ERR s'affichent dessous."""
    console.print()
    console.print(f"[bold cyan][{numero}/{total}][/] [bold]{escape(nom)}[/]")


def afficher_ligne(statut: str, libelle: str, texte: str) -> None:
    """Une ligne sous l'étape en cours : statut coloré, libellé aligné, puis le détail."""
    style = STYLES.get(statut, "bold")
    compteur[statut] += 1
    console.print(f"  [{style}]{statut:<4}[/] {escape(libelle):<{LARGEUR_LIBELLE}} | {escape(texte)}",
                  no_wrap=True, overflow="ellipsis")


class GestionnaireConsole(logging.Handler):
    """Gestionnaire de journal qui affiche les avertissements et les erreurs comme des lignes WARN et ERR.

    Un message journalisé avec extra={"console": False} reste dans le fichier sans s'afficher :
    le pipeline l'utilise quand il affiche déjà la même information dans sa propre ligne.
    """

    def __init__(self, niveau: int = logging.WARNING) -> None:
        super().__init__(niveau)

    def emit(self, record: logging.LogRecord) -> None:
        if getattr(record, "console", True) is False:
            return
        statut = "ERR" if record.levelno >= logging.ERROR else "WARN"
        afficher_ligne(statut, record.name.rsplit(".", 1)[-1], record.getMessage().splitlines()[0])


def afficher_bilan(duree: float, morceaux: Iterable[str]) -> None:
    """La ligne de fin : durée, puis les compteurs séparés par des barres."""
    console.print()
    console.print(f"[bold]Terminé en {duree:.0f} s[/] — " + " | ".join(escape(m) for m in morceaux))


def nouveau_tableau(titre: str, *colonnes: str, droite: Iterable[str] = ()) -> Table:
    """Un tableau encadré aux coins arrondis ; les colonnes nommées dans `droite` sont alignées à droite."""
    tableau = Table(title=titre, box=box.ROUNDED, title_style="bold")
    a_droite = set(droite)
    for colonne in colonnes:
        tableau.add_column(colonne, justify="right" if colonne in a_droite else "left")
    return tableau


def pointes(moyennes: pd.Series) -> tuple[int | None, int | None]:
    """Heures de la pointe du matin (avant midi) et du soir (à partir de midi)."""
    matin = moyennes[moyennes.index < 12]
    soir = moyennes[moyennes.index >= 12]
    return (int(matin.idxmax()) if not matin.empty else None,
            int(soir.idxmax()) if not soir.empty else None)


def afficher_resume(df: pd.DataFrame, nom_fichier: str | None = None, attendu: int | None = None,
                    centrales: list | None = None, entete: bool = True) -> None:
    """Affiche les résultats sous forme de tableaux : chiffres clés, profil horaire et grandes centrales."""
    if entete:
        afficher_entete()

    if df.empty:
        console.print("  Aucune mesure à afficher.")
        return

    plus_haute = df.loc[df["demande_mw"].idxmax()]
    plus_basse = df.loc[df["demande_mw"].idxmin()]

    # --- Chiffres clés ---
    cles = nouveau_tableau("Demande d'électricité au Québec : chiffres clés", "Indicateur", "Valeur",
                           droite=["Valeur"])
    if nom_fichier:
        cles.add_row("Fichier consolidé", nom_fichier)
    cles.add_row("Période", f"du {df['date'].min():%d/%m/%Y %H:%M} au {df['date'].max():%d/%m/%Y %H:%M}")
    mesures = formater_nombre(len(df))
    if attendu is not None:
        mesures += " (conforme)" if len(df) == attendu else f" (écart : {attendu} attendues)"
    cles.add_row("Heures mesurées", mesures)
    cles.add_row("Demande moyenne", formater_mw(df["demande_mw"].mean()))
    cles.add_row("Plus haute", f"{formater_mw(plus_haute['demande_mw'])} le {plus_haute['date']:%d/%m à %H:%M}")
    cles.add_row("Plus basse", f"{formater_mw(plus_basse['demande_mw'])} le {plus_basse['date']:%d/%m à %H:%M}")
    cles.add_row("Écart", formater_mw(plus_haute["demande_mw"] - plus_basse["demande_mw"]))
    if "taux_utilisation_pct" in df and df["taux_utilisation_pct"].notna().any():
        cles.add_row("Part de la capacité à la pointe", f"{df['taux_utilisation_pct'].max():.1f} %".replace(".", ","))
    if "anomalie" in df:
        cles.add_row("Heures signalées par le contrôle", formater_nombre(int(df["anomalie"].sum())))
    console.print()
    console.print(cles)

    # --- Profil horaire ---
    moyennes = df.groupby("heure")["demande_mw"].mean().round().astype(int)
    minimum, maximum = moyennes.min(), moyennes.max()
    matin, soir = pointes(moyennes)

    profil = nouveau_tableau("Demande moyenne par heure", "Heure", "Demande", "", "", droite=["Heure", "Demande"])
    for heure, valeur in moyennes.items():
        repere = "pointe du matin" if heure == matin else "pointe du soir" if heure == soir else ""
        profil.add_row(f"{heure} h", formater_mw(valeur), f"[cyan]{longueur_barre(valeur, minimum, maximum)}[/]",
                       f"[bold yellow]{repere}[/]" if repere else "")
    console.print(profil)

    if matin is not None:
        console.print(f"  Pointe du matin : {matin} h ({formater_mw(moyennes[matin])})")
    if soir is not None:
        console.print(f"  Pointe du soir  : {soir} h ({formater_mw(moyennes[soir])})")

    # --- Grandes centrales ---
    if centrales:
        grandes = sorted(centrales, key=lambda centrale: centrale.puissance_mw, reverse=True)[:5]
        tableau = nouveau_tableau("Les 5 plus grandes centrales hydroélectriques", "Centrale", "Puissance",
                                  droite=["Puissance"])
        for centrale in grandes:
            tableau.add_row(centrale.nom, formater_mw(centrale.puissance_mw))
        total = sum(centrale.puissance_mw for centrale in centrales)
        tableau.add_row(f"[bold]Total, {len(centrales)} centrales[/]", f"[bold]{formater_mw(total)}[/]")
        console.print()
        console.print(tableau)
