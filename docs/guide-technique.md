# Guide technique

Ce guide décrit le fonctionnement interne du pipeline : le format de chaque source, le rôle de chaque module et de chaque fonction, le contrôle de qualité et l'organisation des tests. Pour la présentation générale, voir le [README](../README.md). Les diagrammes UML sont réunis dans la page [Conception et diagrammes](conception.md).

## 1. Vue d'ensemble

Le pipeline suit le découpage ETL :

```
EXTRACTION            ZONE BRUTE           TRANSFORMATION                         CHARGEMENT
─────────────         ──────────           ──────────────────────────────────    ──────────
API demande    ─┐
API météo      ─┼──►  data/raw/*.json  ──► typage ─► qualité ─► consolidation ──► data/processed/*.csv
Scraping       ─┘
centrales
```

Chaque exécution de `python -m src.pipeline` :

1. collecte les trois sources et sauvegarde chacune dans la zone brute ;
2. combine **tous** les fichiers bruts de demande pour former l'historique ;
3. contrôle la qualité de l'historique ;
4. passe la demande à l'heure, la fusionne avec la température et calcule le taux d'utilisation ;
5. écrit le CSV consolidé et affiche le résumé ;
6. retourne le code de sortie 0, ou 1 en cas d'échec.

## 2. Configuration

Tout ce qui peut changer est regroupé dans `src/config.py`. Aucune autre partie du code ne contient d'URL ni de chemin.

| Constante | Valeur | Rôle |
|---|---|---|
| `URL_DEMANDE` | JSON de la demande d'Hydro-Québec | Source 1 |
| `URL_METEO`, `PARAMS_METEO` | API Forecast d'Open-Meteo, Montréal, `past_days: 7`, fuseau `America/Toronto` | Source 3 |
| `URL_CENTRALES` | Liste des centrales hydroélectriques au Québec, Wikipédia | Source 2 |
| `USER_AGENT` | Nom du projet et moyen de contact | Identification auprès des sites |
| `TIMEOUT_SECONDES` | 30 | Délai maximal d'une requête |
| `RACINE` | Calculée depuis l'emplacement de `config.py` | Chemins valides sur n'importe quel ordinateur |
| `DOSSIER_RAW`, `DOSSIER_PROCESSED`, `DOSSIER_LOGS` | `data/raw`, `data/processed`, `logs` | Emplacements des fichiers |
| `SEUIL_VARIATION_MW` | 2 000 | Seuil des variations brusques |

## 3. Extraction

Les trois modules de collecte partagent la même exception, `ErreurCollecte` (`collecte/erreurs.py`). Toutes les pannes prévues sont converties en cette seule erreur, journalisée avec le niveau `ERROR`.

### 3.1 Demande d'électricité — `collecte/api_demande.py`

**Format de la source**

```json
{
  "recentHour": "2026-12-11T11:15:00",
  "nbDateAvecData": 142,
  "details": [
    { "date": "2026-12-10T07:15:00", "valeurs": { "demandeTotal": 28300.0 } },
    { "date": "2026-12-11T23:45:00", "valeurs": { } }
  ]
}
```

- Fenêtre de 48 heures : la veille et la journée en cours, soit 192 créneaux de 15 minutes.
- Les créneaux futurs existent, avec un objet `valeurs` vide.
- `nbDateAvecData` donne le nombre de créneaux remplis : il sert de contrôle après l'extraction.
- Dates au format ISO 8601, en heure locale du Québec, sans fuseau.

**`telecharger_demande(url, timeout)`** suit quatre blocs de vérification :

| Bloc | Vérification | Erreur levée |
|---|---|---|
| 1 | Requête HTTP | Délai dépassé, ou serveur injoignable |
| 2 | Code de statut 200 | `Réponse HTTP 404 pour …` |
| 3 | Décodage JSON | `Le contenu reçu n'est pas du JSON valide` |
| 4 | Présence de la clé `details` | `La clé 'details' est absente du JSON reçu` |

L'ordre des `except` compte : `Timeout` est une sous-classe de `RequestException`, il doit donc être attrapé en premier.

### 3.2 Température horaire — `collecte/api_meteo.py`

**Format de la source**

```json
{
  "timezone": "America/Toronto",
  "hourly": {
    "time":           ["2026-12-10T00:00", "2026-12-10T01:00"],
    "temperature_2m": [-1.0, -1.0]
  }
}
```

- Deux listes parallèles, associées par leur position.
- Heures sans secondes : le format de conversion diffère de celui d'Hydro-Québec.
- Les coordonnées renvoyées diffèrent légèrement de celles demandées : la température provient d'une case du modèle météo, pas d'une station.

**`telecharger_meteo(url, params, timeout)`** reprend les blocs 1 à 3 de la demande. Le bloc 4 vérifie que les deux listes existent **et qu'elles ont la même longueur**. Sans ce contrôle, un décalage associerait chaque température à la mauvaise heure, sans aucune erreur.

### 3.3 Centrales hydroélectriques — `collecte/robots.py` et `collecte/scraping_centrales.py`

**Vérification du `robots.txt`**

| Fonction | Rôle |
|---|---|
| `url_robots(url)` | Construit l'adresse du `robots.txt` à la racine du site |
| `analyser_robots(texte)` | Transforme son contenu en `RobotFileParser` |
| `peut_collecter(url, agent)` | Télécharge le fichier avec le vrai `User-Agent` et répond oui ou non |

Politique de prudence :

| Réponse du serveur | Décision |
|---|---|
| 200 | On applique les règles du fichier |
| 404 | Autorisé : aucune restriction déclarée |
| 403, 500… | Refusé |
| Aucune réponse | Refusé |

**Format observé dans le HTML**

- Tableau de classe `wikitable`, titres dans des `<th>`, valeurs dans des `<td>`.
- Puissances écrites à la française : `1&nbsp;903` (espace insécable `\xa0`) et `204,5`.
- Notes de bas de page dans des `<sup class="reference">`, collées aux noms et aux titres.
- Texte après certains liens : `<a>Jean-Lesage</a> (Manic-2)`.
- La classe `jquery-tablesorter` visible dans l'inspecteur est ajoutée par le JavaScript du navigateur : elle n'existe pas dans le HTML reçu par `requests`.

**Fonctions du scraper**

| Fonction | Rôle |
|---|---|
| `telecharger_page(url, agent, timeout)` | Vérifie le `robots.txt`, puis télécharge le HTML |
| `nettoyer_nombre(texte)` | Retire les notes, les espaces et convertit la virgule ; retourne `None` si ce n'est pas un nombre |
| `trouver_tableau_centrales(soupe)` | Choisit le tableau qui contient les colonnes `Centrale hydroélectrique` et `Puissance (MW)` |
| `extraire_centrales(html)` | Retire les notes, repère les colonnes par leur titre et extrait 5 champs par centrale |

Champs extraits : `nom`, `type`, `puissance_mw`, `mise_en_service`, `region`. Les lignes incomplètes et les puissances illisibles sont ignorées et comptées dans le journal.

## 4. Zone brute et chargement

`src/stockage.py`

| Fonction | Rôle |
|---|---|
| `formater_date_fichier(moment)` | Date au format `AAAAMMJJ_HHMM` |
| `sauvegarder_json(donnees, dossier, prefixe, moment)` | Écrit un JSON daté, en UTF-8, indenté ; crée le dossier au besoin |
| `lire_json(chemin)` | Relit un fichier JSON |
| `sauvegarder_csv(df, dossier, prefixe, moment)` | Écrit le CSV consolidé en `utf-8-sig`, sans index |
| `dernier_fichier(dossier, prefixe)` | Retourne le fichier le plus récent d'une source, ou `None` |

Fichiers produits :

```
data/raw/demande_20261214_1025.json      demande, telle que reçue
data/raw/meteo_20261214_1025.json        météo, telle que reçue
data/raw/centrales_20261214_1025.json    liste des centrales extraite
data/processed/observatoire_20261214_1025.csv
```

Deux collectes dans la même minute portent le même nom : la seconde remplace la première. Avec une collecte toutes les 6 heures, ce cas ne se produit pas en exploitation normale.

## 5. Transformation

`src/transformation.py`

| Fonction | Entrée | Sortie |
|---|---|---|
| `extraire_mesures(donnees)` | JSON d'Hydro-Québec | Liste de `{"date", "demande_mw"}`, créneaux vides écartés |
| `vers_dataframe(mesures)` | Liste de mesures | DataFrame trié, `date` en `datetime64`, `demande_mw` en `int64` |
| `enrichir(df)` | DataFrame daté | Ajoute `heure`, `jour_semaine`, `type_jour` |
| `meteo_vers_dataframe(donnees)` | JSON d'Open-Meteo | DataFrame `date`, `temperature_c`, températures manquantes écartées |

Points d'attention :

- `.get("valeurs", {}).get("demandeTotal")` lit la valeur sans planter sur un créneau vide ou incomplet.
- Les noms de jours viennent d'une liste en français, pas de la langue du système.
- `enrichir()` travaille sur une copie : le DataFrame reçu n'est jamais modifié.

## 6. Contrôle de qualité

`src/qualite.py`

| Fonction | Règle | Traitement |
|---|---|---|
| `retirer_doublons(df)` | Même date dans plusieurs fichiers bruts | Garde la valeur collectée en dernier |
| `signaler_trous(df)` | Plus de 15 minutes entre deux mesures | `WARNING` avec le début, la fin et la durée |
| `signaler_variations_brusques(df, seuil_mw)` | Plus de 2 000 MW entre deux mesures **consécutives** | Colonnes `variation_mw` et `anomalie`, `WARNING` |
| `controler_qualite(df, seuil_mw)` | Trie, dédoublonne, signale | Retourne le DataFrame annoté |

**Choix du seuil.** Sur les données réelles, les variations entre deux mesures de 15 minutes ne dépassent pas 784 MW, même pendant la montée du matin. L'anomalie du 11 décembre atteint −4 547 MW. Le seuil de 2 000 MW se situe entre les deux.

**Mesures consécutives seulement.** La variation n'est calculée que si l'écart entre deux mesures est exactement de 15 minutes. Après un trou, la variation vaut `NaN` et la mesure n'est jamais signalée à tort.

**Limite.** La règle détecte les ruptures, pas les niveaux anormaux qui suivent une rupture.

## 7. Consolidation

`src/fusion.py`

| Fonction | Rôle |
|---|---|
| `demande_par_heure(df)` | Regroupe les mesures par heure : moyenne, nombre de mesures, anomalie si au moins une mesure est signalée |
| `fusionner(demande_horaire, meteo)` | Jointure `inner` sur la date ; aligne d'abord le type des dates |
| `ajouter_taux_utilisation(df, capacite_mw)` | Demande ÷ puissance installée × 100, à une décimale |

La capacité est la somme des puissances extraites de Wikipédia : 36 778 MW pour 63 centrales, à 0,3 % du chiffre publié par Hydro-Québec dans son rapport annuel 2023.

## 8. Pipeline et résilience

`src/pipeline.py`

| Fonction | Rôle |
|---|---|
| `collecter(nom, telecharger, prefixe, dossier)` | Télécharge et sauvegarde le brut ; en cas d'`ErreurCollecte`, utilise le dernier fichier brut de la source |
| `charger_historique_demande(dossier)` | Combine tous les fichiers bruts de demande |
| `executer()` | Enchaîne toutes les étapes, retourne le tableau final et le chemin du CSV |
| `main()` | Configure le journal, lance `executer()`, retourne 0 ou 1 |

Comportement en cas de panne :

```
Télécharger ─► réussi ? ─ oui ─► sauvegarder le brut ─► utiliser ces données
                  │
                 non
                  ▼
    Fichier brut de secours ? ─ oui ─► WARNING, utiliser le dernier fichier brut
                  │
                 non
                  ▼
        CRITICAL, code de sortie 1
```

Seule `ErreurCollecte` est rattrapée. Une erreur de programmation n'est pas masquée par le filet de sécurité.

## 9. Graphiques

`src/graphiques.py`

Après la sauvegarde du CSV, `main()` redessine les trois graphiques de la documentation dans `docs/captures/`. Les noms de fichiers ne changent pas : le README affiche donc toujours la dernière version.

| Fonction | Rôle |
|---|---|
| `tracer_profil_horaire(df, dossier)` | Une courbe par jour complet (24 heures), les quatre derniers au maximum |
| `tracer_demande_temperature(df, dossier)` | Heures de 0 h à 4 h sans anomalie, avec la droite de tendance et sa pente en MW par degré |
| `tracer_chronologie(df, dossier)` | Toute la série : la ligne est coupée à chaque trou, le trou est grisé et les heures signalées sont en rouge |
| `generer_graphiques(df, dossier)` | Appelle les trois et retourne la liste des fichiers créés |

Un graphique sans assez de données n'est pas tracé : un `WARNING` l'explique dans le journal, et l'ancienne image reste en place. Il faut au moins un jour complet pour le profil, et trois heures de nuit avec deux températures différentes pour la tendance.

Les graphiques sont un bonus. Si l'un d'eux plante, `main()` journalise l'erreur en `ERROR` et retourne quand même 0 : le CSV est déjà sauvegardé, et la collecte est réussie. C'est le seul endroit où toutes les exceptions sont rattrapées, et c'est voulu.

`matplotlib` utilise le moteur `Agg`, qui dessine dans des fichiers sans ouvrir de fenêtre. Il fonctionne donc aussi quand le Planificateur de tâches lance le pipeline sans que personne ne soit connecté.

Pour redessiner sans recollecter, à partir du dernier CSV : `python -m src.graphiques`.

Sur GitHub, le README ne change qu'après un push des nouvelles images :

```powershell
git add docs/captures
git commit -m "Graphiques à jour"
git push
```

## 10. Journalisation

`src/journal.py` configure le logger racine une seule fois, au point d'entrée : un fichier `logs/pipeline.log` en UTF-8 et la console, avec le format :

```
2026-12-14 10:25:41 | WARNING | src.qualite              | Variation brusque de -4547 MW le 11/12 à 10:45 (seuil : 2000 MW)
```

| Niveau | Usage |
|---|---|
| `INFO` | Déroulement normal : téléchargements, fichiers, décomptes |
| `WARNING` | Situation inhabituelle mais gérée : trou, variation brusque, source de secours, `robots.txt` refusé |
| `ERROR` | Échec d'une collecte, graphique impossible à tracer |
| `CRITICAL` | Arrêt du pipeline |

Les créneaux vides d'Hydro-Québec sont un comportement normal de la source : ils sont journalisés en `INFO`, pour que les vrais avertissements ne se perdent pas.

## 11. Tests

| Fichier | Tests | Ce qui est vérifié |
|---|---|---|
| `test_api_demande.py` | 8 | Succès, statut HTTP, JSON invalide, structure, délai, réseau, journal |
| `test_api_meteo.py` | 8 | Mêmes cas, paramètres envoyés, listes de longueurs différentes |
| `test_robots.py` | 7 | Règles `Allow` / `Disallow`, 404, 403, site injoignable |
| `test_scraping_centrales.py` | 14 | Nettoyage des nombres (6 cas paramétrés), choix du tableau, notes, ligne incomplète, refus du `robots.txt` |
| `test_stockage.py` | 10 | Noms datés, création des dossiers, aller-retour JSON et CSV, accents, dernier fichier |
| `test_transformation.py` | 12 | Créneaux vides, types, tri, enrichissement, météo |
| `test_qualite.py` | 11 | Doublons, chute du 11 décembre, trou de 36 heures, tri préalable |
| `test_fusion.py` | 6 | Moyenne horaire, heures incomplètes, propagation de l'anomalie, jointure |
| `test_pipeline.py` | 6 | Fichier de secours, absence de secours, codes de sortie, graphiques en panne |
| `test_graphiques.py` | 12 | Jours complets, heures de nuit, pente connue, trous, trois images créées, cas sans données |
| `test_affichage.py` | 7 | Format des MW, barres, pointes, DataFrame vide |
| `test_journal.py` | 2 | Fichier, niveau et message |
| `test_donnees_reelles.py` | 6 | Vrai fichier figé : conformité, pas de trou, plage réaliste |
| `test_integration.py` | 3 | Sources en direct, exclus par défaut |
| **Total** | **112** | |

Les échantillons des tests unitaires reprennent des valeurs réelles, modifiées pour couvrir les cas limites. Le fichier `tests/donnees/demande_reelle.json` est une vraie réponse d'Hydro-Québec, figée pour que les tests restent reproductibles.

## 12. Exploitation

| Tâche | Commande |
|---|---|
| Lancer le pipeline | `python -m src.pipeline` |
| Redessiner les graphiques seulement | `python -m src.graphiques` |
| Code de sortie | `$LASTEXITCODE` |
| Tous les tests sans Internet | `pytest -v` |
| Tests d'intégration | `pytest -v -m integration` |
| Fin du journal | `Get-Content logs\pipeline.log -Encoding UTF8 -Tail 20` |
| Planifier toutes les 6 heures | `schtasks /Create /TN "Observatoire HQ - Collecte" /TR "<chemin>\collecter.bat" /SC HOURLY /MO 6 /F` |
| Supprimer la tâche | `schtasks /Delete /TN "Observatoire HQ - Collecte" /F` |

Les modules gardent un bloc de test manuel, pratique pour le débogage : `python -m src.collecte.api_demande`, `python -m src.collecte.scraping_centrales`, `python -m src.qualite`.
