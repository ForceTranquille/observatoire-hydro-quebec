import pandas as pd
import pytest
from PIL import Image

from src import graphiques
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
    chemins = generer_graphiques(tableau(), tmp_path, animer=False)

    assert sorted(c.name for c in chemins) == ["demande-temperature.png", "profil-horaire.png", "qualite-chronologie.png"]
    assert all(c.stat().st_size > 0 for c in chemins)


def test_generer_graphiques_ne_fait_rien_avec_un_tableau_vide(tmp_path):
    assert generer_graphiques(pd.DataFrame(), tmp_path, animer=False) == []
    assert list(tmp_path.iterdir()) == []


def test_profil_horaire_saute_si_aucun_jour_complet(tmp_path, caplog):
    assert tracer_profil_horaire(tableau(heures=10), tmp_path, animer=False) is None
    assert "aucun jour complet" in caplog.text


def test_temperature_saute_s_il_manque_des_points(tmp_path, caplog):
    assert tracer_demande_temperature(tableau(heures=2), tmp_path, animer=False) is None
    assert "heures de nuit utilisables" in caplog.text


def test_chronologie_trace_meme_avec_un_trou_et_une_anomalie(tmp_path):
    df = pd.concat([tableau(heures=24), tableau("2026-12-12 00:00", heures=24)], ignore_index=True)
    df.loc[5, "anomalie"] = True

    chemin = tracer_chronologie(df, tmp_path, animer=False)

    assert chemin.name == "qualite-chronologie.png"


# --- animations GIF ---

@pytest.fixture
def animation_courte(monkeypatch):
    """Pas de pauses : les tests restent rapides."""
    monkeypatch.setattr(graphiques, "PAUSE_FINALE_SECONDES", 0)
    monkeypatch.setattr(graphiques, "PAUSE_INITIALE_SECONDES", 0)


def test_generer_graphiques_cree_aussi_les_trois_animations(tmp_path, animation_courte):
    generer_graphiques(tableau(), tmp_path)

    gifs = sorted(tmp_path.glob("*.gif"))
    assert [g.name for g in gifs] == ["demande-temperature.gif", "profil-horaire.gif", "qualite-chronologie.gif"]


def test_le_profil_horaire_se_dessine_une_heure_par_image(tmp_path, animation_courte):
    tracer_profil_horaire(tableau(), tmp_path)

    # le graphique complet d'abord, puis une image par heure
    with Image.open(tmp_path / "profil-horaire.gif") as gif:
        assert gif.n_frames == 1 + 24


def test_la_premiere_image_du_gif_est_le_graphique_complet(tmp_path, animation_courte):
    tracer_profil_horaire(tableau(), tmp_path)

    with Image.open(tmp_path / "profil-horaire.gif") as gif:
        gif.seek(0)
        premiere = gif.convert("RGB").tobytes()
        gif.seek(gif.n_frames - 1)
        assert premiere == gif.convert("RGB").tobytes()


def test_la_pause_finale_ajoute_des_images_identiques(tmp_path, monkeypatch):
    monkeypatch.setattr(graphiques, "PAUSE_FINALE_SECONDES", 1)
    monkeypatch.setattr(graphiques, "IMAGES_PAR_SECONDE", 2)

    tracer_profil_horaire(tableau(), tmp_path)

    # le graphique complet, 24 heures, puis la dernière image répétée ; Pillow fusionne les images identiques consécutives
    with Image.open(tmp_path / "profil-horaire.gif") as gif:
        assert 25 <= gif.n_frames <= 27


def test_sans_animation_aucun_gif(tmp_path):
    generer_graphiques(tableau(), tmp_path, animer=False)

    assert list(tmp_path.glob("*.gif")) == []
