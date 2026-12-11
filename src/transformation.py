import pandas as pd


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

    return mesures


def vers_dataframe(mesures):
    """Construit le DataFrame et donne à chaque colonne son vrai type."""
    df = pd.DataFrame(mesures, columns=COLONNES)

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%dT%H:%M:%S")
    df["demande_mw"] = df["demande_mw"].round().astype("int64")

    return df.sort_values("date").reset_index(drop=True)


def enrichir(df):
    """Ajoute les colonnes utiles à l'analyse : heure, jour et type de jour."""
    df = df.copy()

    numero_jour = df["date"].dt.day_of_week  # 0 = lundi ... 6 = dimanche

    df["heure"] = df["date"].dt.hour
    df["jour_semaine"] = numero_jour.map(dict(enumerate(JOURS)))
    df["type_jour"] = numero_jour.map(lambda n: "fin de semaine" if n >= 5 else "semaine")

    return df


if __name__ == "__main__":
    from src.config import DOSSIER_RAW
    from src.stockage import lire_json

    # On repart du dernier fichier brut, sans retélécharger
    dernier_fichier = sorted(DOSSIER_RAW.glob("demande_*.json"))[-1]
    donnees = lire_json(dernier_fichier)

    df = enrichir(vers_dataframe(extraire_mesures(donnees)))

    print("Fichier lu :", dernier_fichier.name)
    print("Lignes :", len(df), "| attendu (nbDateAvecData) :", donnees["nbDateAvecData"])
    print()
    print(df.head(10))
    print()
    print(df.dtypes)
    print()
    print("Demande moyenne par heure (MW) :")
    print(df.groupby("heure")["demande_mw"].mean().round().astype(int))