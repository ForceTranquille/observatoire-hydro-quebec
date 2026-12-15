LARGEUR_BARRE = 40
LARGEUR_CADRE = 62


def formater_mw(valeur):
    """Formate un nombre de mégawatts avec une espace comme séparateur de milliers."""
    return f"{round(valeur):,} MW".replace(",", " ")


def titre(texte):
    print()
    print(f"── {texte} ".ljust(LARGEUR_CADRE, "─"))


def longueur_barre(valeur, minimum, maximum):
    """Longueur de barre proportionnelle à la position de la valeur entre le min et le max."""
    if maximum == minimum:
        return "█" * LARGEUR_BARRE
    proportion = (valeur - minimum) / (maximum - minimum)
    return "█" * (1 + round(proportion * (LARGEUR_BARRE - 1)))


def afficher_entete():
    """Affiche le bandeau du programme."""
    print("═" * LARGEUR_CADRE)
    print("  OBSERVATOIRE HYDRO-QUÉBEC · Demande d'électricité au Québec")
    print("═" * LARGEUR_CADRE)


def afficher_section(numero, total, nom):
    """Ouvre une étape du pipeline : [2/6] Nom. Ses détails et ses avertissements s'affichent dessous."""
    print()
    print(f"  [{numero}/{total}] {nom}")


def afficher_detail(libelle, texte):
    """Une ligne de détail sous l'étape en cours, alignée en colonnes."""
    print(f"        {libelle:<13} {texte}")


def afficher_resume(df, nom_fichier=None, attendu=None, entete=True):
    """Affiche un résumé lisible de la demande d'électricité dans le terminal."""
    if entete:
        afficher_entete()

    if df.empty:
        print("  Aucune mesure à afficher.")
        return

    # --- Informations générales ---
    titre("Données")
    if nom_fichier:
        print(f"  Fichier source : {nom_fichier}")

    debut, fin = df["date"].min(), df["date"].max()
    print(f"  Période        : du {debut:%d/%m/%Y %H:%M} au {fin:%d/%m/%Y %H:%M}")

    if attendu is None:
        print(f"  Mesures        : {len(df)}")
    else:
        statut = "✔ conforme" if len(df) == attendu else f"✘ écart, {attendu} attendues"
        print(f"  Mesures        : {len(df)} ({statut})")

    # --- Statistiques clés ---
    plus_haute = df.loc[df["demande_mw"].idxmax()]
    plus_basse = df.loc[df["demande_mw"].idxmin()]

    titre("Statistiques")
    print(f"  Demande moyenne : {formater_mw(df['demande_mw'].mean())}")
    print(f"  Plus haute      : {formater_mw(plus_haute['demande_mw'])}  le {plus_haute['date']:%d/%m à %H:%M}")
    print(f"  Plus basse      : {formater_mw(plus_basse['demande_mw'])}  le {plus_basse['date']:%d/%m à %H:%M}")
    print(f"  Écart           : {formater_mw(plus_haute['demande_mw'] - plus_basse['demande_mw'])}")

    # --- Profil horaire ---
    moyennes = df.groupby("heure")["demande_mw"].mean().round().astype(int)
    minimum, maximum = moyennes.min(), moyennes.max()

    matin = moyennes[moyennes.index < 12]
    soir = moyennes[moyennes.index >= 12]
    pointes = set()
    if not matin.empty:
        pointes.add(matin.idxmax())
    if not soir.empty:
        pointes.add(soir.idxmax())

    titre("Demande moyenne par heure")
    for heure, valeur in moyennes.items():
        repere = "  ◄ pointe" if heure in pointes else ""
        print(f"  {heure:>2} h  {formater_mw(valeur):>10}  {longueur_barre(valeur, minimum, maximum)}{repere}")

    print()
    print(f"  Barres relatives : de {formater_mw(minimum)} (la plus courte) à {formater_mw(maximum)} (la plus longue).")

    if not matin.empty:
        print(f"  Pointe du matin : {matin.idxmax()} h ({formater_mw(matin.max())})")
    if not soir.empty:
        print(f"  Pointe du soir  : {soir.idxmax()} h ({formater_mw(soir.max())})")
    print("═" * LARGEUR_CADRE)