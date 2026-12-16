# Guide technique

Ce guide décrit le fonctionnement interne du pipeline : le format de chaque source, le rôle de chaque module et de chaque fonction, le contrôle de qualité et l'organisation des tests. Pour la présentation générale, voir le [README](https://github.com/ForceTranquille/observatoire-hydro-quebec). Les décisions techniques et les limites connues sont aux sections [18](#18-décisions-techniques) et [19](#19-limites-connues). Les diagrammes UML sont réunis dans la page [Conception et diagrammes](conception.md).

## 1. Vue d'ensemble

Le pipeline suit le découpage ETL :

```
EXTRACTION            ZONE BRUTE           TRANSFORMATION                         CHARGEMENT
─────────────         ──────────           ──────────────────────────────────    ──────────
API demande    ─┐                                                                  ┌─► data/processed/*.csv
API météo      ─┼──►  data/raw/*.json  ──► typage ─► qualité ─► consolidation ──┼─► SQL : PostgreSQL
Scraping       ─┘                                                                  ├─► NoSQL : MongoDB
centrales                                                                           └─► S3 → Glue → Athena (AWS)
```

Chaque exécution de `python mod_main.py` (ou `python -m src.pipeline`) :

1. collecte les trois sources et sauvegarde chacune dans la zone brute ;
2. publie chaque mesure de demande dans Kafka (collecte en flux) ;
3. combine **tous** les fichiers bruts de demande pour former l'historique ;
4. contrôle la qualité de l'historique ;
5. passe la demande à l'heure, la fusionne avec la température et calcule le taux d'utilisation ;
6. écrit le CSV consolidé, puis l'enregistre dans une base SQL et une base NoSQL ;
7. redessine les graphiques (PNG et GIF animés) et affiche le résumé ;
8. retourne le code de sortie 0, ou 1 en cas d'échec.

Deux autres commandes complètent le pipeline : `python mod_main.py consommer` lit le flux Kafka, et `python mod_main.py aws` publie le CSV sur AWS. Airflow enchaîne toutes ces étapes toutes les 6 heures, sous forme de tâches ([section 17](#17-orchestration-avec-airflow)).

### Organisation du code

Le code de `src/` est rangé en packages qui suivent les étapes du pipeline. Le nom du dossier dit à quelle étape appartient un module :

```
src/
├── collecte/        extraction : api_demande, api_meteo, scraping_centrales, robots, erreurs
├── traitement/      transformation, qualite, fusion
├── stockage/        chargement : fichiers (zone brute JSON, CSV consolidé), bases (PostgreSQL, MongoDB)
├── flux/            collecte en flux avec Kafka : producteur, consommateur
├── cloud/           etl_aws : S3, crawler Glue, Athena
├── sortie/          affichage (console), graphiques
├── commun/          config, journal, modele : partagés par tous les autres
├── orchestration/   les DAG Airflow et leurs étapes
├── pipeline.py      enchaîne les étapes pour python mod_main.py
└── demarrage.py     python mod_main.py demarrer
```

`commun` ne dépend d'aucun autre package : tous peuvent s'en servir sans risque d'import circulaire. Les packages d'étapes restent indépendants les uns des autres, sauf là où une étape a besoin d'une autre (`flux` range ses messages avec `stockage`, `cloud` relit le CSV avec `stockage`), et seuls `pipeline.py` et `orchestration` les assemblent tous.

## 2. Configuration

Tout ce qui peut changer est regroupé dans `src/commun/config.py`. Aucune autre partie du code ne contient d'URL ni de chemin.

| Constante | Valeur | Rôle |
|---|---|---|
| `URL_DEMANDE` | JSON de la demande d'Hydro-Québec | Source 1 |
| `URL_METEO`, `PARAMS_METEO` | API Forecast d'Open-Meteo, Montréal, `past_days: 7`, fuseau `America/Toronto` | Source 3 |
| `URL_CENTRALES` | Liste des centrales hydroélectriques au Québec, Wikipédia | Source 2 |
| `USER_AGENT` | Nom du projet et moyen de contact | Identification auprès des sites |
| `TIMEOUT_SECONDES` | 30 | Délai maximal d'une requête |
| `RACINE` | Calculée depuis l'emplacement de `commun/config.py` | Chemins valides sur n'importe quel ordinateur |
| `DOSSIER_RAW`, `DOSSIER_PROCESSED`, `DOSSIER_LOGS` | `data/raw`, `data/processed`, `logs` | Emplacements des fichiers |
| `SEUIL_VARIATION_MW` | 2 000 | Seuil des variations brusques |
| `DOSSIER_CAPTURES` | `docs/captures` | Graphiques du README |
| `KAFKA_SERVEURS`, `SUJET_DEMANDE`, `GROUPE_CONSOMMATEUR` | `localhost:9092` (dans `.env`), `hydro-quebec.demande`, `observatoire-hydro-quebec` | Collecte en flux ; sans `KAFKA_SERVEURS`, la publication est sautée |
| `POSTGRES` | Hôte, port, base, utilisateur et mot de passe, lus dans `.env` | Connexion à PostgreSQL ; sans mot de passe, l'écriture SQL est sautée |
| `MONGODB_URI`, `MONGODB_BASE` | Lus dans `.env` | Connexion à MongoDB ; sans adresse, l'écriture NoSQL est sautée |

## 3. Extraction

| Source | Méthode | Format | Fréquence | Licence |
|---|---|---|---|---|
| [Demande d'électricité au Québec](https://www.hydroquebec.com/documents-donnees/donnees-ouvertes/), Hydro-Québec | API REST | JSON | 15 minutes, sur 48 heures | CC BY-NC 4.0 |
| [Open-Meteo](https://open-meteo.com/), Montréal | API REST | JSON | 1 heure | CC BY 4.0 |
| [Centrales hydroélectriques au Québec](https://fr.wikipedia.org/wiki/Liste_des_centrales_hydro%C3%A9lectriques_au_Qu%C3%A9bec), Wikipédia | Scraping | HTML | Fixe | CC BY-SA 4.0 |

Les trois modules de collecte partagent la même exception, `ErreurCollecte` (`collecte/erreurs.py`). Toutes les pannes prévues passent par `journaliser_erreur(log, message)`, du même fichier : elle écrit le message au niveau `ERROR` dans le journal du module, puis retourne l'`ErreurCollecte` que le module lève.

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
| `pause_aleatoire(pauses)` | Attend 13, 15 ou 18 secondes, au hasard, entre le `robots.txt` et la page |
| `extraire_centrales(html)` | Retire les notes, repère les colonnes par leur titre et extrait 5 champs par centrale |

Chaque ligne devient un objet `Centrale`. Les lignes incomplètes et les puissances illisibles sont ignorées et comptées dans le journal.

### 3.4 Le modèle objet — `commun/modele.py`

`Centrale` est une classe `NamedTuple` : des attributs nommés et typés, et un objet immuable une fois créé.

| Élément | Rôle |
|---|---|
| `nom`, `puissance_mw` | Attributs obligatoires |
| `type`, `mise_en_service`, `region` | Attributs facultatifs, vides par défaut |
| `vers_dict()` | Sérialise l'objet en dictionnaire, pour l'écrire en JSON |
| `Centrale.depuis_dict(donnees)` | Désérialise un dictionnaire lu dans un fichier JSON |
| `capacite_totale(centrales)` | Additionne les puissances d'une liste de centrales |

Le pipeline fait l'aller-retour complet : `telecharger_centrales()` sérialise les objets pour la zone brute, puis `executer()` les désérialise avant de calculer la capacité. Le fichier de secours, en cas de panne de Wikipédia, est donc relu exactement comme une collecte fraîche.

## 4. Zone brute et chargement

`src/stockage/fichiers.py`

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

`src/traitement/transformation.py`

| Fonction | Entrée | Sortie |
|---|---|---|
| `extraire_mesures(donnees)` | JSON d'Hydro-Québec | Liste de `{"date", "demande_mw"}`, créneaux vides écartés |
| `vers_dataframe(mesures)` | Liste de mesures | DataFrame trié, `date` en `datetime64`, `demande_mw` en `int64` |
| `ajouter_colonnes_calendrier(df)` | DataFrame daté | Ajoute `heure`, `jour_semaine`, `type_jour` |
| `meteo_vers_dataframe(donnees)` | JSON d'Open-Meteo | DataFrame `date`, `temperature_c`, températures manquantes écartées |

Points d'attention :

- `.get("valeurs", {}).get("demandeTotal")` lit la valeur sans planter sur un créneau vide ou incomplet.
- Les noms de jours viennent d'une liste en français, pas de la langue du système.
- `ajouter_colonnes_calendrier()` travaille sur une copie : le DataFrame reçu n'est jamais modifié.

## 6. Contrôle de qualité

`src/traitement/qualite.py`

| Fonction | Règle | Traitement |
|---|---|---|
| `retirer_doublons(df)` | Même date dans plusieurs fichiers bruts | Garde la valeur collectée en dernier |
| `signaler_trous(df)` | Plus de 15 minutes entre deux mesures | `WARNING` avec le début, la fin et la durée |
| `signaler_variations_brusques(df, seuil_mw)` | Plus de 2 000 MW entre deux mesures **consécutives** | Colonnes `variation_mw` et `anomalie`, `WARNING` |
| `controler_qualite(df, seuil_mw)` | Trie, dédoublonne, signale | Retourne le DataFrame annoté |

**Choix du seuil.** Sur les données réelles, les variations entre deux mesures de 15 minutes ne dépassent pas 784 MW, même pendant la montée du matin. L'anomalie du 11 décembre atteint −4 547 MW. Le seuil de 2 000 MW se situe entre les deux.

**Mesures consécutives seulement.** La variation n'est calculée que si l'écart entre deux mesures est exactement de 15 minutes. Après un trou, la variation vaut `NaN` et la mesure n'est jamais signalée à tort.

![Chronologie de la demande : ligne coupée aux trous de collecte, heures signalées en rouge](captures/qualite-chronologie.gif)

**Le cas du 11 décembre.** À 10 h 45, la demande passe de 26 243 MW à 21 696 MW, puis reste basse. La démarche suivie, de l'observation à la décision :

1. **Hypothèse** : une valeur provisoire, corrigée plus tard par Hydro-Québec.
2. **Test** : deux collectes à 14 minutes d'intervalle donnent la même valeur. Hypothèse écartée.
3. **Voisines** : ce n'est pas un point isolé, mais un changement de niveau soutenu.
4. **Météo** : +1 °C, une variation normale qui n'explique rien.
5. **Cause** : aucune panne majeure rapportée ce jour-là.
6. **Décision** : la mesure est signalée, documentée et conservée. Sa cause reste inconnue.

**Limite.** La règle détecte les ruptures, pas les niveaux anormaux qui suivent une rupture.

## 7. Consolidation

`src/traitement/fusion.py`

| Fonction | Rôle |
|---|---|
| `demande_par_heure(df)` | Regroupe les mesures par heure : moyenne, nombre de mesures, anomalie si au moins une mesure est signalée |
| `fusionner(demande_horaire, meteo)` | Jointure `inner` sur la date ; aligne d'abord le type des dates |
| `ajouter_taux_utilisation(df, capacite_mw)` | Demande ÷ puissance installée × 100, à une décimale |

La capacité est la somme des puissances extraites de Wikipédia : 36 778 MW pour 63 centrales, à 0,3 % du chiffre publié par Hydro-Québec dans son rapport annuel 2023.

Le tableau final, une ligne par heure (exemple réel : [`docs/exemple/observatoire_exemple.csv`](exemple/observatoire_exemple.csv), 71 heures du 10 au 14 décembre 2026) :

| Colonne | Type | Description | Exemple |
|---|---|---|---|
| `date` | date et heure | Début de l'heure, heure du Québec | `2026-12-10 07:00:00` |
| `demande_mw` | entier | Moyenne des mesures de l'heure, en MW | `28247` |
| `nb_mesures` | entier | Mesures de 15 minutes dans l'heure (4 si complète) | `4` |
| `anomalie` | booléen | Au moins une mesure de l'heure a été signalée | `False` |
| `temperature_c` | décimal | Température à Montréal, en °C | `-1.9` |
| `taux_utilisation_pct` | décimal | Demande ÷ puissance installée, en % | `76.8` |
| `heure` | entier | Heure de la journée, de 0 à 23 | `7` |
| `jour_semaine` | texte | Nom du jour | `jeudi` |
| `type_jour` | texte | `semaine` ou `fin de semaine` | `semaine` |

## 8. Pipeline et résilience

`src/pipeline.py`

| Fonction | Rôle |
|---|---|
| `collecter(nom, telecharger, prefixe, dossier)` | Télécharge et sauvegarde le brut ; en cas d'`ErreurCollecte`, utilise le dernier fichier brut de la source |
| `telecharger_centrales()` | Scrape les centrales et sérialise les objets `Centrale` en dictionnaires |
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

## 9. Persistance SQL et NoSQL

`src/stockage/bases.py` · `docker-compose.yml` · `.env.example`

Après le CSV, le tableau horaire et les centrales sont enregistrés dans deux bases, pour montrer les deux grandes familles. Les deux serveurs tournent dans Docker.

| | SQL (relationnel) | NoSQL (document) |
|---|---|---|
| Moteur | PostgreSQL 16, image `postgres:16.6-alpine` | MongoDB 7, image `mongo:7.0.15` |
| Pilote Python | `psycopg` 3 | `pymongo` |
| Forme | Tables `demande_horaire` et `centrales`, colonnes typées (`TIMESTAMP`, `BOOLEAN`, `SMALLINT`…) | Collections `demande_horaire` et `centrales`, documents JSON |
| Clé | `date` en clé primaire ; `id` auto-incrémenté pour les centrales | `_id` = la date au format ISO |
| Règles | Contraintes `CHECK` : demande positive, heure de 0 à 23, 1 à 4 mesures, type de jour connu | Aucun schéma imposé : la validation reste dans le code |
| Mise à jour | `INSERT … ON CONFLICT (date) DO UPDATE` | `replace_one(…, upsert=True)` |

Les deux écritures sont **idempotentes** : relancer le pipeline met les heures à jour au lieu de les dupliquer. Les centrales, un instantané de la page, sont remplacées en entier à chaque exécution.

| Fonction | Rôle |
|---|---|
| `vers_enregistrements(df)` | Convertit le DataFrame en dictionnaires aux types Python simples (`datetime`, `int`, `None` pour une température manquante) |
| `connecter_sql(parametres)` | Ouvre une connexion PostgreSQL (délai de 5 s) et crée les tables au besoin |
| `enregistrer_sql(df, centrales, parametres)` | Écrit tout dans **une seule transaction** : si une ligne viole une contrainte, rien n'est écrit |
| `lire_sql(requete, parametres_requete, parametres)` | Exécute un `SELECT` paramétré (`%s`) et retourne un DataFrame |
| `connecter_mongodb(uri, base)` | Retourne la base MongoDB, ou `None` si `MONGODB_URI` n'est pas défini |
| `enregistrer_nosql(df, centrales, base)` | Un document par heure, remplacé s'il existe déjà |
| `enregistrer_dans_les_bases(df, centrales, …)` | Écrit dans les deux bases. Une base non configurée est sautée (`INFO`) ; une base en panne est journalisée en `ERROR` sans arrêter le pipeline ni empêcher l'autre |

### Lancer les bases

```powershell
Copy-Item .env.example .env      # puis remplacer les deux mots de passe dans .env
docker compose up -d             # démarre PostgreSQL et MongoDB
docker compose ps                # les deux services doivent être « healthy »
python mod_main.py
```

Les identifiants ne sont écrits nulle part dans le code : `commun/config.py` les lit dans le fichier `.env` avec `python-dotenv`, et `docker-compose.yml` lit le même fichier. Seul le modèle `.env.example`, sans vrai mot de passe, est versionné. Les données survivent à un `docker compose down` grâce aux volumes nommés.

### Interroger les bases

La requête de `python -m src.stockage.bases`, sur les données réelles :

```sql
SELECT jour_semaine, ROUND(AVG(demande_mw)) AS demande_moyenne, MAX(demande_mw) AS pointe
FROM demande_horaire
GROUP BY jour_semaine
ORDER BY pointe DESC;
```

Directement dans le conteneur :

```powershell
docker exec -it observatoire-postgres psql -U observatoire -d observatoire_hydro_quebec
docker exec -it observatoire-mongodb mongosh -u observatoire -p
```

### Tests

- Les tests PostgreSQL utilisent le vrai serveur de Docker, dans un **schéma temporaire** créé pour chaque test puis supprimé : les données réelles ne sont jamais touchées. Si le serveur ne répond pas, ces tests sont sautés (`skipped`) au lieu d'échouer.
- Les tests MongoDB utilisent `mongomock`, une imitation de MongoDB en mémoire.
- Les pannes des deux bases sont simulées avec `monkeypatch`.

## 10. Collecte en flux avec Kafka

`src/flux/producteur.py` · `src/flux/consommateur.py`

Hydro-Québec publie une nouvelle mesure toutes les 15 minutes : c'est un flux. En plus du traitement par lots (le CSV toutes les 6 heures), chaque mesure est publiée dans Kafka, puis lue par un consommateur indépendant.

```
pipeline ──► producteur ──► [ courtier Kafka · sujet hydro-quebec.demande ] ──► consommateur ──► MongoDB · demande_flux
                                        ▲
                                    Zookeeper
```

| Notion du cours | Dans le projet |
|---|---|
| Producteur | `diffuser_demande()`, appelé par le pipeline juste après la collecte de la demande |
| Courtier (*broker*) et Zookeeper | Deux conteneurs de `docker-compose.yml`, images `confluentinc/cp-kafka:7.6.1` et `cp-zookeeper:7.6.1` |
| Sujet (*topic*) | `hydro-quebec.demande`, créé automatiquement au premier message |
| Message | Clé = date de la mesure ; valeur = JSON `{"date", "demande_mw", "source"}` |
| Consommateur et groupe | `python mod_main.py consommer`, groupe `observatoire-hydro-quebec` |
| Découplage | Le producteur ne sait pas qui lit ; le consommateur lit à son rythme, même si le pipeline est arrêté |

| Fonction | Rôle |
|---|---|
| `creer_producteur(serveurs)` | Producteur avec clés texte, valeurs JSON et `acks="all"` (message confirmé par le courtier) |
| `vers_messages(demande)` | Transforme le DataFrame en paires (clé, valeur) |
| `publier_demande(demande, producteur, sujet)` | Envoie chaque mesure puis attend la confirmation (`flush()`) |
| `diffuser_demande(demande, serveurs)` | Publie si `KAFKA_SERVEURS` est défini ; une panne de Kafka est journalisée en `ERROR` sans arrêter le pipeline |
| `creer_consommateur(serveurs, sujet, groupe)` | Lit depuis le premier message non traité du groupe ; arrêt après 10 s sans message |
| `consommer(consommateur, base, collection)` | Range chaque message dans MongoDB, puis confirme son offset |
| `main()` | Code de sortie 0 ou 1, comme le pipeline |

**Aucun message perdu, aucun doublon.** L'offset n'est confirmé (`commit()`) qu'après l'écriture dans MongoDB : si le consommateur s'arrête en cours de route, le message est relu au lancement suivant. Comme la date sert de clé et que l'écriture remplace le document de la même date, cette relecture ne crée pas de doublon. Le pipeline republie aussi les 48 heures disponibles à chaque exécution : même effet, même protection.

### Essayer

```powershell
docker compose up -d                 # Zookeeper et Kafka démarrent avec les bases
python mod_main.py                   # le pipeline publie la demande dans Kafka
python mod_main.py consommer         # le consommateur lit le sujet et remplit MongoDB
docker exec -it observatoire-kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic hydro-quebec.demande --from-beginning --max-messages 3
```

La dernière commande affiche les trois premiers messages du sujet, directement depuis le conteneur.

### Tests

Le producteur et le consommateur reçoivent leurs objets Kafka en paramètre : les tests leur passent de faux objets qui gardent les messages en mémoire. On vérifie l'ordre des envois, la confirmation, l'absence de doublon à la relecture, la confirmation d'offset après chaque écriture et les pannes du courtier.

## 11. Graphiques

`src/sortie/graphiques.py`

Après la sauvegarde du CSV, `main()` redessine les trois graphiques de la documentation dans `docs/captures/`, chacun en deux versions : une image fixe (PNG), pour le rapport et la présentation, et une animation (GIF), affichée dans le README, où la courbe se trace pas à pas. Les noms de fichiers ne changent pas : le README affiche donc toujours la dernière version.

| Fonction | Rôle |
|---|---|
| `tracer_profil_horaire(df, dossier)` | Une courbe par jour complet (24 heures), les quatre derniers au maximum |
| `tracer_demande_temperature(df, dossier)` | Heures de 0 h à 4 h sans anomalie, avec la droite de tendance et sa pente en MW par degré |
| `tracer_chronologie(df, dossier)` | Toute la série : la ligne est coupée à chaque trou et les heures signalées sont en rouge |
| `enregistrer_figure(fig, dossier, nom, nb_etapes, dessiner_etape)` | Sauvegarde le PNG, puis, si une fonction d'étape est fournie, le GIF animé avec `FuncAnimation` et `PillowWriter` |
| `generer_graphiques(df, dossier, animer=True)` | Appelle les trois et retourne la liste des PNG créés ; `animer=False` saute les GIF (tests rapides) |

Un graphique sans assez de données n'est pas tracé : un `WARNING` l'explique dans le journal, et l'ancienne image reste en place. Il faut au moins un jour complet pour le profil, et trois heures de nuit avec deux températures différentes pour la tendance.

### Les animations

Chaque fonction de tracé dessine d'abord le graphique complet, l'enregistre en PNG, puis définit une petite fonction `dessiner_etape(k)` qui n'affiche que les `k` premières étapes. `FuncAnimation` l'appelle pour chaque image du GIF :

| Graphique | Une étape | Nombre d'étapes |
|---|---|---|
| Profil horaire | Une heure de plus, pour tous les jours en même temps | 24 |
| Demande et température | Une heure de nuit de plus, dans l'ordre du temps ; la droite de tendance apparaît à la fin | Nombre d'heures de nuit |
| Chronologie | La courbe avance dans le temps ; une heure signalée s'allume en rouge quand la courbe l'atteint | 48 au plus |

L'animation tourne à 12 images par seconde, puis la dernière image reste 4 secondes à l'écran avant que l'animation recommence (`PAUSE_FINALE_SECONDES`). Pillow fusionne ces images identiques en une seule, de 4 secondes. Les GIF sont rendus à 80 ppp (800 × 416 pixels) et pèsent de 30 à 300 Ko, assez légers pour GitHub. Leur calcul ajoute une vingtaine de secondes au pipeline.

Les graphiques sont un bonus. Si l'un d'eux plante, `main()` journalise l'erreur en `ERROR` et retourne quand même 0 : le CSV est déjà sauvegardé, et la collecte est réussie. C'est le seul endroit où toutes les exceptions sont rattrapées, et c'est voulu.

`matplotlib` utilise le moteur `Agg`, qui dessine dans des fichiers sans ouvrir de fenêtre. Il fonctionne donc aussi quand le Planificateur de tâches lance le pipeline sans que personne ne soit connecté.

Pour redessiner sans recollecter, à partir du dernier CSV : `python -m src.sortie.graphiques`.

Sur GitHub, le README ne change qu'après un push des nouvelles images :

```powershell
git add docs/captures
git commit -m "Graphiques à jour"
git push
```

## 12. Journalisation

`src/commun/journal.py` configure le logger racine une seule fois, au point d'entrée. Le fichier `logs/pipeline.log`, en UTF-8, reçoit tout à partir du niveau `INFO`, avec le format :

```
2026-12-14 10:25:41 | WARNING | src.traitement.qualite              | Variation brusque de -4547 MW le 11/12 à 10:45 (seuil : 2000 MW)
```

| Niveau | Usage |
|---|---|
| `INFO` | Déroulement normal : téléchargements, fichiers, décomptes |
| `WARNING` | Situation inhabituelle mais gérée : trou, variation brusque, source de secours, `robots.txt` refusé |
| `ERROR` | Échec d'une collecte, graphique impossible à tracer, base de données injoignable |
| `CRITICAL` | Arrêt du pipeline |

Les créneaux vides d'Hydro-Québec sont un comportement normal de la source : ils sont journalisés en `INFO`, pour que les vrais avertissements ne se perdent pas.

### La console du pipeline

`python mod_main.py` branche le journal sur `GestionnaireConsole` (`sortie/affichage.py`, avec la bibliothèque `rich`). La console ne montre pas le journal ligne par ligne : un bandeau, les six étapes numérotées, une ligne `OK`, `WARN` ou `ERR` par résultat, le bilan, puis les tableaux de résultats. Les avertissements et les erreurs du journal s'affichent comme des lignes `WARN` et `ERR` à l'étape où ils surviennent.

```
╭───────────────────────────────────────────────────────────────────────────────────────────────╮
│  OBSERVATOIRE HYDRO-QUÉBEC  v1.0.0                                                            │
│  Demande d'électricité, météo et centrales : API, scraping, Kafka, SQL et NoSQL (420-C71-BB)  │
╰───────────────────────────────────────────────────────────────────────────────────────────────╯

[1/6] Collecte des sources (API et scraping)
  OK   Hydro-Québec (API)             | 192 créneaux de 15 min | en direct
  WARN Open-Meteo, Montréal (API)     | 192 heures de température | secours : meteo_20261214_2316.json
  OK   Wikipédia (scraping)           | 63 centrales | 36 778 MW | en direct

[3/6] Contrôle de qualité et consolidation
  WARN qualite                        | Trou de 36 h 30 min dans les données : du 11/12 à 11:30 au 13/12 à 00:00
  WARN qualite                        | Variation brusque de -4547 MW le 11/12 à 10:45 (seuil : 2000 MW)
  OK   Historique                     | 9 fichiers bruts de demande combinés
  OK   Tableau horaire                | 84 heures | du 10/12 00:00 au 14/12 23:00
  WARN Contrôle de qualité            | 1 heure signalée | 1 trou de collecte | aucune mesure supprimée

[5/6] Bases de données : PostgreSQL (SQL) et MongoDB (NoSQL)
  OK   PostgreSQL                     | 84 heures et 63 centrales enregistrées
  OK   MongoDB                        | 84 heures et 63 centrales enregistrées

Terminé en 23 s — Sources en direct : 2 sur 3 | Kafka : 84 mesures | Bases : 2 sur 2 | Avertissements : 3 | Erreurs : 0
```

Suivent trois tableaux encadrés : les chiffres clés (période, moyenne, plus haute et plus basse demande, part de la capacité à la pointe, heures signalées), la demande moyenne par heure avec ses barres et ses deux pointes, et les cinq plus grandes centrales avec le total.

| Fonction (`sortie/affichage.py`) | Rôle |
|---|---|
| `afficher_entete()` | Le bandeau, avec la version tirée de `src/__init__.py` |
| `afficher_section(numero, total, nom)` | Ouvre une étape : `[3/6] Nom` |
| `afficher_ligne(statut, libelle, texte)` | Une ligne `OK`, `WARN` ou `ERR`, alignée en colonnes ; compte les statuts pour le bilan |
| `GestionnaireConsole` | Gestionnaire de journal qui affiche les `WARNING` et `ERROR` comme des lignes `WARN` et `ERR` ; un message journalisé avec `extra={"console": False}` reste dans le fichier sans s'afficher |
| `afficher_bilan(duree, morceaux)` | La ligne de fin |
| `afficher_resume(df, …, centrales)` | Les tableaux de résultats |

`collecter()` note la provenance de chaque source (en direct ou fichier de secours) et `enregistrer_dans_les_bases()` retourne l'état de chaque base (`ok`, `sautée` ou `erreur`) : c'est ce qui donne les lignes des étapes 1 et 5. Les commandes `consommer` et `aws`, et les tâches Airflow, gardent le journal complet dans la console.

## 13. Tests

| Fichier | Tests | Ce qui est vérifié |
|---|---|---|
| `test_api_demande.py` | 8 | Succès, statut HTTP, JSON invalide, structure, délai, réseau, journal |
| `test_api_meteo.py` | 8 | Mêmes cas, paramètres envoyés, listes de longueurs différentes |
| `test_robots.py` | 7 | Règles `Allow` / `Disallow`, 404, 403, site injoignable |
| `test_scraping_centrales.py` | 17 | Nettoyage des nombres (6 cas paramétrés), choix du tableau, notes, ligne incomplète, refus du `robots.txt`, pause aléatoire et son ordre |
| `test_fichiers.py` | 11 | Noms datés, création des dossiers, aller-retour JSON et CSV, accents, dernier fichier |
| `test_transformation.py` | 12 | Créneaux vides, types, tri, enrichissement, météo |
| `test_qualite.py` | 14 | Doublons, chute du 11 décembre, trou de 36 heures, durée lisible, tri préalable |
| `test_fusion.py` | 6 | Moyenne horaire, heures incomplètes, propagation de l'anomalie, jointure |
| `test_modele.py` | 5 | Valeurs par défaut, aller-retour JSON, capacité totale |
| `test_bases.py` | 13 | Création des tables, mise à jour sans doublon en SQL et en NoSQL, contraintes `CHECK`, transaction annulée, base non configurée, panne d'une base |
| `test_pipeline.py` | 12 | Fichier de secours, provenance de chaque source, absence de secours, codes de sortie, graphiques en panne, accords au pluriel, trous du tableau horaire, sérialisation des centrales |
| `test_flux.py` | 15 | Messages et clés, confirmation, Kafka absent ou en panne, rangement dans MongoDB, relecture sans doublon, offsets, commandes de `mod_main.py`, dont `aws` |
| `test_etl_aws.py` | 17 | Buckets existants ou créés, dépôt sans BOM et remplacé, crawler prêt, en échec ou trop lent, requête Athena réussie ou refusée, chaîne complète, identifiants absents, piste selon l'erreur |
| `test_orchestration.py` | 21 | Lecture des zones de fichiers, chemin du CSV en texte pour le XCom, tâches sautées sans Kafka ou sans AWS, échec quand Kafka n'a pas tout reçu, piste d'erreur AWS, identifiants illisibles, ordre des tâches des deux DAG, règle de la tâche `fin`, `collecter()` et `imprimer()` (avec Airflow seulement) |
| `test_graphiques.py` | 15 | Jours complets, heures de nuit, pente connue, trois images créées, cas sans données, trois GIF créés, une image par heure, pause finale, aucun GIF sans animation |
| `test_affichage.py` | 11 | Format des MW et des nombres, barres, pointes, lignes OK / WARN / ERR, gestionnaire de console, tableau des centrales, DataFrame vide |
| `test_journal.py` | 5 | Fichier, niveau et message, détails de Kafka masqués, console réduite aux avertissements, gestionnaire de console fourni |
| `test_donnees_reelles.py` | 6 | Vrai fichier figé : conformité, pas de trou, plage réaliste |
| `test_integration.py` | 3 | Sources en direct, exclus par défaut |
| **Total** | **206** | |

Les échantillons des tests unitaires reprennent des valeurs réelles, modifiées pour couvrir les cas limites. Le fichier `tests/donnees/demande_reelle.json` est une vraie réponse d'Hydro-Québec, figée pour que les tests restent reproductibles.

### Vérifications de bout en bout

- Le profil horaire calculé par Athena, dans le nuage, est identique à celui de pandas sur le poste, à 1 MW près (arrondi).
- Les 63 centrales scrapées totalisent 36 778 MW, contre 36 885 MW dans le rapport annuel 2023 d'Hydro-Québec : 0,3 % d'écart.
- Le pipeline, le flux Kafka (158 messages publiés et relus), l'ETL AWS (24 lignes de résultat dans Athena) et les deux DAG Airflow ont été exécutés pour de vrai.

### Couverture

`pytest -q --cov` mesure les lignes de `src/` exécutées par les tests (configuration dans `.coveragerc`). En CI, avec un vrai PostgreSQL, le total est de 88 % ; sur un poste sans PostgreSQL ni Airflow, de 86 %. Les écarts viennent surtout de `pipeline.py` (affichage de `main()`, couvert par l'exécution réelle plutôt que par des tests), de `stockage/bases.py` (chemins qui demandent un vrai PostgreSQL) et des deux DAG, chargés seulement quand Airflow est installé. Les blocs `if __name__ == "__main__":` sont exclus de la mesure.

## 14. Docker et intégration continue

### L'image du pipeline — `Dockerfile`

| Choix | Raison |
|---|---|
| `FROM python:3.11-slim` | Image officielle légère, la version utilisée en classe |
| `requirements.txt` (bibliothèques d'exécution seulement) copié et installé **avant** le code | Docker garde cette couche en cache : changer une ligne de code ne réinstalle pas les bibliothèques |
| Seuls `mod_main.py` et `src/` sont copiés | `.dockerignore` exclut `.env`, `.venv`, `data/`, `logs/`, `docs/` et `tests/` : aucun secret ni fichier local dans l'image |
| `ENV TZ=America/Toronto` et le paquet `tzdata` | Sans fuseau, un conteneur vit en UTC : les fichiers bruts seraient datés avec 5 heures d'avance |
| `CMD ["python", "mod_main.py"]` | Le même point d'entrée que sur Windows |

Le service `pipeline` de `docker-compose.yml` utilise cette image. Il ne démarre pas avec `docker compose up` (profil `pipeline`) : on le lance à la demande.

```powershell
docker compose build pipeline
docker compose run --rm pipeline
```

Dans un conteneur, `localhost` désigne le conteneur lui-même. Le service remplace donc les adresses du `.env` par les noms des services : `postgres`, `mongodb:27017` et `kafka:29092`, l'écoute interne de Kafka. Les dossiers `data/`, `logs/` et `docs/captures/` sont montés depuis Windows : les fichiers produits restent sur le poste.

### La chaîne CI — `.github/workflows/ci.yml`

Les six étapes vues en classe, sur GitHub Actions :

| Étape | Dans la chaîne |
|---|---|
| 1. *Pull* | Le développeur part de la dernière version de `main` |
| 2. *Push* | Un push ou une pull request sur `main` déclenche la chaîne |
| 3. Serveur CI | Une machine Ubuntu de GitHub, avec un service PostgreSQL 16 jetable |
| 4. *Build* | Installation de `requirements-dev.txt`, contrôle du code avec `flake8`, 203 tests (PostgreSQL compris ; les 3 tests d'Airflow sont sautés) avec la mesure de la couverture, construction de l'image Docker |
| 5. Notification | Résumé dans l'onglet Actions, avec le pourcentage de couverture ; courriel de GitHub si la chaîne échoue ; badge rouge ou vert dans le README |
| 6. Livrable | Artefact téléchargeable : le rapport de tests (`rapport-tests.xml`), le rapport de couverture (`couverture.xml`) et l'exemple de tableau consolidé |

Le mot de passe du PostgreSQL de la chaîne est écrit en clair dans le fichier : c'est voulu, la base est créée pour la chaîne puis détruite, elle ne protège rien. Les vrais mots de passe restent dans `.env`, sur le poste.

## 15. ETL sur AWS

`src/cloud/etl_aws.py` · commande `python mod_main.py aws`

Le pipeline ETL vu en classe, sur AWS Academy Learner Lab :

```
data/processed/observatoire_*.csv
      │  1. dépôt (boto3)
      ▼
s3://<bucket d'entrée>/input/demande_horaire/observatoire.csv
      │  2. le crawler Glue lit le CSV et crée la table demande_horaire
      ▼
catalogue Glue · base observatoire_hydro_quebec
      │  3. requête SQL Athena : demande moyenne et pointe par heure
      ▼
s3://<bucket de sortie>/output/resultats/profil_horaire.csv
```

| Fonction | Rôle |
|---|---|
| `creer_bucket(s3, nom, region)` | Réutilise le bucket s'il existe déjà (créé dans la console, par exemple), sinon le crée |
| `piste_pour_erreur_aws(erreur)` | Traduit l'erreur AWS en piste concrète : session expirée, droit refusé, nom de bucket déjà pris |
| `deposer_csv(s3, chemin_csv, bucket)` | Dépose le dernier CSV consolidé dans le dossier `input/`, **sans le BOM** qu'Athena lirait dans le nom de la première colonne ; remplace le dépôt précédent, puisque le CSV contient déjà tout l'historique |
| `preparer_crawler(glue, …)` | Crée la base du catalogue et le crawler, avec le rôle `LabRole` du Learner Lab |
| `lancer_crawler(glue, …)` | Lance le crawler et attend qu'il soit prêt (10 minutes au plus) ; signale un crawler en échec |
| `interroger_athena(athena, requete, …)` | Exécute la requête, attend son résultat et le retourne dans un DataFrame |
| `publier_resultat(s3, identifiant, …)` | Copie le CSV écrit par Athena sous un nom stable : `output/resultats/profil_horaire.csv` |
| `executer_etl_aws(…)` et `main()` | Les trois étapes, et un code de sortie 0 ou 1 |

#### Les dossiers `input/` et `output/`

Dans un bucket S3, un « dossier » n'est qu'un préfixe dans le nom de l'objet. Le lab du cours impose ses propres buckets (`data-science-bucket--…` et `glue-1950-bucket--…`) et interdit d'en créer : les préfixes `input/` et `output/` gardent visible le rôle de chaque fichier, quels que soient les noms des buckets.

#### Quand l'ETL AWS tourne

Les identifiants du Learner Lab expirent à la fin de chaque session. L'ETL AWS tourne donc seulement quand une session est ouverte : à la main avec `python mod_main.py aws`, ou par la tâche Airflow `publier_aws`, qui est sautée quand elle ne trouve pas d'identifiants.

#### Identifiants

boto3 les lit dans `C:\Users\<vous>\.aws\credentials`, jamais dans le dépôt. Au début de chaque session, recopier le bloc *AWS Details → AWS CLI* du Learner Lab dans ce fichier, puis vérifier avec `aws sts get-caller-identity`.

#### Droits du Learner Lab

Le rôle `voclabs` refuse `s3:CreateBucket`, par programme comme dans la console, et `s3:DeleteObject`. Le programme utilise donc les deux buckets fournis par le lab : il vérifie qu'ils existent avant toute tentative de création, et remplace un seul objet à chaque dépôt.

#### Rôle du crawler

Le crawler Glue a besoin d'un rôle IAM que le lab nous laisse lui confier (`iam:PassRole`). Son nom dépend du lab : `LabRole` dans le Learner Lab général, `gluelab` dans le lab Glue du cours. Le mettre dans `GLUE_ROLE`, dans `.env`.

#### Noms des buckets

Un nom de bucket est unique dans tout AWS. Si `observatoire-hydro-quebec-input` est déjà pris, changer `S3_ENTREE` et `S3_SORTIE` dans `.env`.

```powershell
aws sts get-caller-identity          # la session Learner Lab répond
python mod_main.py                   # un CSV consolidé à jour
python mod_main.py aws               # S3 → Glue → Athena → S3, puis le résultat à l'écran
aws s3 ls s3://<bucket de sortie>/output/resultats/
```

Les tests utilisent `moto`, une imitation d'AWS en mémoire, pour S3 et le catalogue Glue ; le crawler et Athena, qui prennent du temps, sont imités par de petites classes qui passent par les mêmes états (`RUNNING`, `READY`, `SUCCEEDED`, `FAILED`). Aucun test n'envoie de requête vers AWS.

## 16. Exploitation

### Tout démarrer en une commande

À chaque nouvelle session du Learner Lab, le jeton AWS expire, les buckets du lab changent de suffixe (`data-science-bucket--<suffixe>`, `glue-1950-bucket--<suffixe>`) et l'éditeur Athena garde l'ancien emplacement de résultats. `python mod_main.py demarrer` (module `demarrage.py`) remet tout en place, dans l'ordre :

1. demande le bloc *AWS Details → AWS CLI* du lab et l'écrit dans `~/.aws/credentials` (l'ancien fichier est gardé en `credentials.bak`) ; Entrée sur une ligne vide sans rien coller garde les identifiants actuels ;
2. retrouve les deux buckets de la session et met `S3_ENTREE` et `S3_SORTIE` à jour dans `.env` ;
3. dirige les résultats du groupe Athena `primary` vers `s3://<bucket de sortie>/output/athena/`, pour que la console fonctionne aussi ;
4. démarre tous les conteneurs (`docker compose --profile airflow up -d --wait`) et recrée Airflow si `.env` a changé, puisqu'il ne lit ce fichier qu'au démarrage ;
5. active le DAG, le déclenche et ouvre l'interface d'Airflow.

Prérequis : session du lab démarrée (voyant vert) et Docker Desktop lancé. Les identifiants ne sont jamais affichés ni écrits dans le journal.

### Commandes

| Tâche | Commande |
|---|---|
| Tout démarrer : identifiants du lab, buckets, Athena, Docker, Airflow et le DAG | `python mod_main.py demarrer` |
| Lancer le pipeline | `python mod_main.py` |
| Démarrer les bases de données et Kafka | `docker compose up -d` |
| Lire le flux Kafka et le ranger dans MongoDB | `python mod_main.py consommer` |
| Lancer le pipeline dans un conteneur | `docker compose run --rm pipeline` |
| Lancer l'ETL sur AWS (session Learner Lab ouverte) | `python mod_main.py aws` |
| Démarrer Airflow (interface sur http://localhost:8080) | `docker compose --profile airflow up -d` |
| Arrêter Airflow | `docker compose --profile airflow down` |
| Installer les outils de test | `pip install -r requirements-dev.txt` |
| Interroger la base SQL | `python -m src.stockage.bases` |
| Redessiner les graphiques seulement | `python -m src.sortie.graphiques` |
| Code de sortie | `$LASTEXITCODE` |
| Tous les tests sans Internet | `pytest -v` |
| Tests d'intégration | `pytest -v -m integration` |
| Fin du journal | `Get-Content logs\pipeline.log -Encoding UTF8 -Tail 20` |
| Planifier toutes les 6 heures (`<projet>` = chemin complet du dossier) | `schtasks /Create /TN "Observatoire HQ - Collecte" /TR "<projet>\.venv\Scripts\python.exe <projet>\mod_main.py" /SC HOURLY /MO 6 /F` |
| Supprimer la tâche | `schtasks /Delete /TN "Observatoire HQ - Collecte" /F` |

Les modules gardent un bloc de test manuel, pratique pour le débogage : `python -m src.collecte.api_demande`, `python -m src.collecte.scraping_centrales`, `python -m src.traitement.qualite`.

## 17. Orchestration avec Airflow

Le Planificateur de tâches lance le pipeline d'un seul bloc : s'il échoue, on sait seulement qu'il a échoué. Airflow découpe le même pipeline en tâches, les enchaîne dans un **DAG** (un graphe orienté sans cycle), réessaie une tâche en échec et montre l'état de chacune dans une interface web.

### Le DAG — `orchestration/dag_observatoire.py`

```
debut ──► extraire ──► transformer ──► charger ─────┐
             │             ├─────────► dessiner ────┼──► fin
             │             └─────────► publier_aws ─┤
             └──► diffuser ──► consommer ───────────┘
```

Comme dans le cours, les tâches sont des **opérateurs** : `BashOperator` exécute une commande, `PythonOperator` appelle une fonction Python (`python_callable`). Les dépendances s'écrivent avec `>>`, qui se lit « puis ». Une liste entre crochets crée plusieurs dépendances d'un coup.

| Tâche | Opérateur | Étape ETL | Ce qu'elle fait | Sautée si |
|---|---|---|---|---|
| `debut` | `BashOperator` | — | `echo "Démarrage de la collecte de données"` | jamais |
| `extraire` | `PythonOperator` | Extraction | Collecte les trois sources et sauvegarde le brut daté dans `data/raw` | jamais |
| `transformer` | `PythonOperator` | Transformation | Qualité, consolidation, enrichissement ; écrit le CSV et transmet son chemin | jamais |
| `charger` | `PythonOperator` | Chargement | Écrit le tableau et les centrales dans PostgreSQL (psycopg) et MongoDB (pymongo) | — |
| `dessiner` | `PythonOperator` | Chargement | Redessine les trois graphiques de la documentation | — |
| `publier_aws` | `PythonOperator` | Chargement | S3, crawler Glue, Athena, S3 | aucun identifiant AWS |
| `diffuser` | `PythonOperator` | Flux | Publie les mesures du dernier brut dans Kafka | Kafka non configuré |
| `consommer` | `PythonOperator` | Flux | Range les messages Kafka non lus dans MongoDB | Kafka non configuré |
| `fin` | `BashOperator` | — | `echo "Fin du traitement"`, avec `trigger_rule="none_failed"` : s'exécute même si Kafka ou AWS ont été sautés, pas si une tâche a échoué | — |

Le DAG tourne toutes les 6 heures (`0 */6 * * *`), à l'heure du Québec. `catchup=False` évite de rattraper toutes les exécutions manquées depuis la date de départ, et `max_active_runs=1` empêche deux collectes d'écrire les mêmes fichiers en même temps. Chaque tâche a droit à deux nouveaux essais, à 5 minutes d'intervalle, sauf `publier_aws` : un jeton Learner Lab expiré ne se répare pas tout seul.

Le chemin du CSV passe de `transformer` aux trois tâches suivantes par un modèle Jinja dans `op_kwargs` : `"{{ ti.xcom_pull(task_ids='transformer') }}"`. Airflow le remplace, au moment de l'exécution, par la valeur que `transformer` a retournée.

### Le travail Airflow du cours — `orchestration/dag_travail_airflow.py`

Un second DAG, `travail_airflow`, reprend l'exercice du cours : T1 (`BashOperator`, démarrage), T2 (`PythonOperator` : `imprimer()` appelle `collecter()`, qui retourne « Travail terminée ») et T3 (`BashOperator`, fin), en séquence avec `set_downstream` et `set_upstream`. Il n'a pas d'horaire : on le lance à la main. La comparaison d'Airflow, Prefect, Luigi et NiFi demandée par le même travail est dans [Orchestration](enonce.md#5-travail-airflow).

### Les étapes — `orchestration/etapes.py`

Ce module ne dépend pas d'Airflow : ce sont des fonctions Python ordinaires, testées par `pytest` comme le reste du projet. Le DAG ne fait que les appeler.

| Fonction | Rôle |
|---|---|
| `lire_dernier_brut(prefixe)` | Relit le fichier brut le plus récent d'une source ; lève `ErreurEtape` s'il n'y en a aucun |
| `lire_centrales()` | Désérialise les centrales du dernier brut en objets `Centrale` |
| `lire_consolide(chemin_csv)` | Relit le CSV consolidé, avec la colonne `date` au bon type |
| `identifiants_aws_disponibles()` | True si boto3 trouve des identifiants ; une source d'identifiants en panne compte comme aucune |
| `extraire()`, `transformer()`, `charger(chemin_csv)`, `dessiner(chemin_csv)`, `publier_aws(chemin_csv)`, `diffuser()`, `consommer()` | Une fonction par tâche |

Deux conventions relient les étapes à Airflow :

- **Une étape qui échoue lève une exception.** La tâche passe au rouge, Airflow la réessaie, et l'erreur est dans le journal de la tâche.
- **Une étape qui n'a rien à faire retourne `False`.** Le DAG la marque « sautée » (`AirflowSkipException`) : sans Kafka, `diffuser` et `consommer` sont sautées, pas en échec.

### Échanges entre les tâches

Chaque tâche tourne dans son propre processus. Les tâches ne partagent donc rien en mémoire : elles se passent les données par la zone brute (`data/raw`) et par le CSV consolidé (`data/processed`). Entre `transformer` et les trois tâches suivantes, Airflow ne transmet que le **chemin** du CSV, un texte court rangé dans sa base (un *XCom*). Un tableau de plusieurs milliers de lignes n'a pas sa place dans un XCom.

Pour la même raison, `pipeline.py` a été découpé en deux fonctions, `extraire()` et `transformer()`, utilisées à la fois par `python mod_main.py` et par le DAG : le code n'existe qu'une fois.

### Les bases de données

Airflow ne remplace pas le code de persistance : la tâche `charger` appelle `enregistrer_dans_les_bases()` de `stockage/bases.py`, qui écrit dans PostgreSQL avec **psycopg** et dans MongoDB avec **pymongo**, exactement comme le pipeline en ligne de commande. La tâche `consommer` utilise aussi pymongo, par `flux/consommateur.py`.

Airflow a besoin de sa propre base pour se souvenir des exécutions et de l'état des tâches. Elle tourne dans un conteneur PostgreSQL séparé, `airflow-postgres` : la base du projet ne contient que des données d'Hydro-Québec, et on peut effacer l'historique d'Airflow sans toucher aux données.

### Le conteneur — profil `airflow` de `docker-compose.yml`

| Réglage | Valeur | Pourquoi |
|---|---|---|
| Image | `apache/airflow:3.3.2-python3.11` plus `requirements.txt` | Construite par Compose (`dockerfile_inline`), sans fichier Dockerfile de plus. Les versions sont bloquées par le fichier de contraintes d'Airflow, pour ne rien casser |
| Commande | `standalone` | Lance dans un seul conteneur l'interface web, l'ordonnanceur, le lecteur de DAG et le déclencheur |
| `AIRFLOW__CORE__DAGS_FOLDER` | `src/orchestration` | Airflow lit le DAG directement dans le code du projet, monté en lecture seule |
| `AIRFLOW__CORE__EXECUTOR` | `LocalExecutor` | Les tâches indépendantes (`charger`, `dessiner`, `publier_aws`) tournent en parallèle |
| `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` | `airflow-postgres` | Base de métadonnées séparée ; le mot de passe est celui de `POSTGRES_PASSWORD`, qui ne doit donc pas contenir `@`, `:` ni `/` |
| `AIRFLOW__CORE__SIMPLE_AUTH_MANAGER_ALL_ADMINS` | `True` | Pas d'écran de connexion sur le poste de développement ; l'interface n'écoute que sur `127.0.0.1` |
| Volumes | `data`, `logs`, `docs/captures`, `~/.aws` | Les mêmes dossiers que le pipeline local ; les identifiants AWS en lecture seule |

Les modules du projet sont importés dans les tâches, pas en haut du fichier du DAG : Airflow relit ce fichier toutes les 30 secondes environ, et charger pandas, Kafka et boto3 à chaque lecture ralentirait l'ordonnanceur.

### Essayer

```powershell
docker compose --profile airflow up -d --build   # premier lancement : construit l'image (quelques minutes)
docker compose logs -f airflow                   # attendre « Airflow is ready »
```

1. Ouvrir http://localhost:8080 : les DAG `observatoire_hydro_quebec` et `travail_airflow` apparaissent, en pause.
2. L'activer avec l'interrupteur, puis le lancer avec le bouton ▶ (*Trigger*).
3. La vue *Graph* montre les neuf tâches qui passent au vert l'une après l'autre ; `publier_aws` reste rose (sautée) sans session Learner Lab, et `fin` s'exécute quand même.
4. Un clic sur une tâche, puis *Logs*, affiche le même journal que `python mod_main.py`.

Les identifiants AWS sont relus à chaque exécution : après *Start Lab*, recopier les identifiants dans `~/.aws/credentials`, et la tâche `publier_aws` les verra au prochain lancement, sans redémarrer Airflow.

### Tests

`tests/test_orchestration.py` teste chaque étape avec `monkeypatch`, sans Airflow. Les trois derniers tests, qui vérifient l'ordre des tâches des deux DAG, les nouveaux essais, la règle de la tâche `fin` et les fonctions `collecter()` et `imprimer()`, ne tournent que si Airflow est installé : ils sont sautés en CI et sur le poste Windows, et passent dans un environnement où Airflow 3.3.2 est installé. Les deux DAG ont aussi été exécutés de bout en bout avec `airflow dags test`.

## 18. Décisions techniques

| Choix | Pourquoi |
|---|---|
| **Une zone brute jamais modifiée** | La source ne garde que 48 heures. Les fichiers bruts permettent de bâtir l'historique, de rejouer la transformation après une correction, et servent de secours en cas de panne. |
| **Des noms de fichiers `AAAAMMJJ_HHMM`** | L'ordre alphabétique devient l'ordre chronologique. Trouver le fichier le plus récent se fait avec un simple tri. |
| **Une seule exception, `ErreurCollecte`** | Cinq façons d'échouer (délai, réseau, statut HTTP, JSON invalide, structure), une seule erreur à surveiller pour le pipeline. Les autres erreurs, celles du code, restent visibles. |
| **Signaler au lieu de supprimer** | On ne sait pas si l'anomalie du 11 décembre est réelle. La supprimer serait une décision cachée ; la signaler laisse le choix à l'analyse. |
| **Le tableau Wikipédia repéré par ses titres** | Les colonnes sont trouvées par leur nom, pas par leur position. Le scraper survit à l'ajout d'un tableau ou d'une colonne. |
| **Fusion `inner` sur l'heure** | Seules les heures présentes des deux côtés sont gardées. Les prévisions météo et les heures sans demande sont écartées automatiquement. |
| **Fuseau `America/Toronto` demandé à Open-Meteo** | Sans lui, les heures seraient en UTC, décalées de 5 heures, et la fusion serait fausse sans aucun message d'erreur. |
| **CSV en `utf-8-sig`** | La marque d'ordre des octets fait qu'Excel affiche correctement les accents. |
| **PostgreSQL et MongoDB dans Docker** | Deux vrais serveurs, lancés par un seul `docker compose up -d`, avec des volumes nommés pour garder les données. Les contraintes `CHECK` de PostgreSQL refusent une demande négative ou une heure hors de 0 à 23. |
| **Identifiants dans un `.env` non versionné** | `commun/config.py` et `docker-compose.yml` lisent le même fichier `.env`. Seul le modèle `.env.example`, sans vrai mot de passe, est dans le dépôt. |
| **Kafka en plus du lot, pas à la place** | Le CSV reste produit toutes les 6 heures ; Kafka ajoute une voie en flux, découplée, pour la demande aux 15 minutes. |
| **La date comme clé des messages** | L'offset n'est confirmé qu'après l'écriture dans MongoDB : un message relu remplace son document au lieu de le dupliquer. |
| **Une base absente ne bloque rien** | Sans configuration, l'écriture est sautée ; en panne, elle est journalisée en `ERROR`. Le CSV reste le livrable de référence. |
| **La date comme clé, en SQL comme en NoSQL** | Relancer le pipeline met une heure à jour au lieu de la dupliquer : la persistance est idempotente. |
| **Un seul point d'entrée et un code de sortie** | `python mod_main.py` renvoie 0 ou 1 : le Planificateur de tâches et la chaîne CI savent si l'exécution a réussi. Aucun fichier de script à côté : tout passe par `mod_main.py` et les modules. |
| **Airflow dans Docker, avec sa propre base** | Airflow ne tourne pas sous Windows : il vit dans un conteneur du profil `airflow`. Son historique d'exécutions va dans une base PostgreSQL séparée, pour que la base du projet ne contienne que des données d'Hydro-Québec. Le DAG est un module de `src/orchestration/`, lu par Airflow, jamais lancé à la main. |
| **Les tâches échangent des fichiers** | Chaque tâche Airflow tourne dans son propre processus. Elles s'échangent les données par la zone brute et le CSV consolidé ; seul le chemin du CSV passe d'une tâche à l'autre. |
| **Airflow en local plutôt qu'un service en ligne** | Les identifiants du Learner Lab AWS expirent après chaque session. La collecte reste locale et continue ; la tâche `publier_aws` publie vers le nuage quand une session est ouverte, et se met en « sautée » sinon. |
| **Les buckets du Learner Lab, avec des dossiers `input/` et `output/`** | Le Learner Lab interdit de créer un bucket et de supprimer un objet. L'ETL écrit donc dans les deux buckets fournis, rangés par dossiers, et remplace un seul objet à chaque dépôt au lieu d'en accumuler. |
| **Des opérateurs Bash et Python, comme en classe** | Le DAG reprend la forme vue dans le cours (`BashOperator`, `PythonOperator`, dépendances avec `>>`) plutôt que les décorateurs, plus récents mais moins explicites. |
| **Des GIF à côté des PNG** | GitHub anime un GIF directement dans le README. Le PNG reste pour le rapport et la présentation. |

## 19. Limites connues

- L'historique est court. La collecte a été interrompue du 11 décembre à 11 h 30 au 13 décembre à minuit et ces données sont perdues ; c'est ce qui a mené à l'automatisation.
- La détection repère les ruptures, pas les niveaux anormaux : après la chute du 11 décembre, les heures restées basses ne sont pas signalées.
- La puissance installée n'est pas la puissance disponible. La capacité ne tient compte ni des groupes en entretien, ni de l'éolien, ni des centrales privées.
- La demande d'une heure est une moyenne sur 60 minutes, alors que la température est une valeur ponctuelle au début de l'heure.
- La température de Montréal représente tout le Québec. C'est un biais connu, à corriger avec plusieurs stations pondérées par la population.
- Un modèle entraîné sur l'hiver verra des données d'été très différentes : l'historique devra couvrir au moins une année complète.
- Le Learner Lab interdit de créer un bucket, de supprimer un objet et de passer le rôle `LabRole`, et ses identifiants expirent à chaque session. L'ETL AWS ne tourne donc que pendant une session ouverte.
- Le conteneur Airflow utilise `airflow standalone`, sans écran de connexion, sur le poste seulement. En production, il faudrait séparer l'ordonnanceur et le serveur web, et activer l'authentification.
