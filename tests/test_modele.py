import json

from src.commun.modele import Centrale, capacite_totale


BEAUHARNOIS = Centrale(nom="Beauharnois", puissance_mw=1903.0, type="Fil de l'eau", region="Montérégie")


def test_les_champs_absents_prennent_une_valeur_par_defaut():
    centrale = Centrale(nom="Petite centrale", puissance_mw=12.5)

    assert centrale.type == ""
    assert centrale.mise_en_service == ""


def test_serialisation_puis_deserialisation_redonne_la_meme_centrale():
    texte = json.dumps(BEAUHARNOIS.vers_dict(), ensure_ascii=False)

    assert Centrale.depuis_dict(json.loads(texte)) == BEAUHARNOIS


def test_vers_dict_garde_les_noms_des_champs():
    assert BEAUHARNOIS.vers_dict()["puissance_mw"] == 1903.0


def test_capacite_totale_additionne_les_puissances():
    centrales = [BEAUHARNOIS, Centrale(nom="Shawinigan-2", puissance_mw=200.0)]

    assert capacite_totale(centrales) == 2103.0


def test_capacite_totale_d_une_liste_vide_vaut_zero():
    assert capacite_totale([]) == 0
