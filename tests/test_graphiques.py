import pandas as pd
import pytest

from src.graphiques import (
    generer_graphiques,
    heures_de_nuit,
    jours_complets,
    nom_du_jour,
    pente_temperature,
    tracer_chronologie,
    tracer_demande_temperature,
    tracer_profil_horaire,
    trous,
)


def tableau(debut="2026-12-10 00:00", heures=48):
    """Petit tableau final factice : la demande baisse de 400 MW par degré."""
    dates = pd.date_range(debut, periods=heures, freq="h")
    temperature = [-10 + (i % 24) * 0.5 for i in range(heures)]
    return pd.DataFrame({
        "date": dates,
        "demande_mw": [25000 - 400 * t for t in temperature],
        "anomalie": False,
        "temperature_c": temperature,
        "heure": dates.hour,
    })


# --- fonctions de calcul ---

def test_nom_du_jour_en_francais():
    assert nom_du_jour(pd.Timestamp("2026-12-10")) == "jeudi 10 déc."


def test_jours_complets_ignore_le_jour_commence():
    df = tableau(heures=24 + 10)  # un jour complet, puis 10 heures du lendemain

    assert jours_complets(df) == [pd.Timestamp("2026-12-10")]


def test_jours_complets_garde_seulement_les_derniers():
    df = tableau(heures=24 * 6)

    jours = jours_complets(df, nombre=4)

    assert len(jours) == 4
    assert jours[-1] == pd.Timestamp("2026-12-15")


def test_heures_de_nuit_exclut_anomalies_et_temperatures_manquantes():
    df = tableau(heures=24)
    df.loc[1, "anomalie"] = True
    df.loc[2, "temperature_c"] = None

    assert list(heures_de_nuit(df)["heure"]) == [0, 3, 4]


def test_pente_temperature_retrouve_la_pente_connue():
    nuit = heures_de_nuit(tableau())

    assert pente_temperature(nuit) == pytest.approx(-400)


def test_trous_trouve_une_coupure_de_plus_d_une_heure():
    df = pd.concat([tableau(heures=5), tableau("2026-12-12 00:00", heures=5)])

    assert trous(df) == [(pd.Timestamp("2026-12-10 04:00"), pd.Timestamp("2026-12-12 00:00"))]


def test_trous_ne_signale_rien_pour_une_serie_continue():
    assert trous(tableau()) == []


# --- tracés ---

def test_generer_graphiques_cree_les_trois_images(tmp_path):
    chemins = generer_graphiques(tableau(), tmp_path)

    assert sorted(c.name for c in chemins) == ["demande-temperature.png", "profil-horaire.png", "qualite-chronologie.png"]
    assert all(c.stat().st_size > 0 for c in chemins)


def test_generer_graphiques_ne_fait_rien_avec_un_tableau_vide(tmp_path):
    assert generer_graphiques(pd.DataFrame(), tmp_path) == []
    assert list(tmp_path.iterdir()) == []


def test_profil_horaire_saute_si_aucun_jour_complet(tmp_path, caplog):
    assert tracer_profil_horaire(tableau(heures=10), tmp_path) is None
    assert "aucun jour complet" in caplog.text


def test_temperature_saute_s_il_manque_des_points(tmp_path, caplog):
    assert tracer_demande_temperature(tableau(heures=2), tmp_path) is None
    assert "heures de nuit utilisables" in caplog.text


def test_chronologie_trace_meme_avec_un_trou_et_une_anomalie(tmp_path):
    df = pd.concat([tableau(heures=24), tableau("2026-12-12 00:00", heures=24)], ignore_index=True)
    df.loc[5, "anomalie"] = True

    chemin = tracer_chronologie(df, tmp_path)

    assert chemin.name == "qualite-chronologie.png"
