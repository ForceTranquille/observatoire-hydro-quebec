# Conception et diagrammes

Tous les diagrammes du projet sont réunis ici : la vue d'ensemble de l'architecture ETL, puis six diagrammes UML qui décrivent le pipeline sous des angles complémentaires. GitHub dessine les diagrammes de cette page directement à partir de leur source. Les sources Mermaid (`.mmd`) et une image PNG de chacun sont rangées dans le dossier [`uml/`](uml/), pour les insérer dans un rapport ou une présentation.

## Architecture ETL

Le chemin des données, de la source au fichier final. Chaque module a une seule responsabilité : la collecte ne nettoie rien, la transformation ne télécharge rien, et le pipeline se contente d'enchaîner les étapes.

```mermaid
flowchart LR
    subgraph E["Extraction"]
        direction TB
        HQ["Hydro-Québec<br/>API JSON"]
        OM["Open-Meteo<br/>API JSON"]
        RB{"robots.txt<br/>autorise ?"}
        WP["Wikipédia<br/>scraping HTML"]
        RB -- oui --> WP
    end

    RAW[("Zone brute<br/>data/raw<br/>JSON datés")]
    K[["Kafka<br/>sujet hydro-quebec.demande"]]
    FLUX[("MongoDB<br/>demande_flux")]

    subgraph T["Transformation"]
        direction TB
        TR["Typage<br/>DataFrame"]
        QA["Qualité<br/>doublons · trous · variations"]
        FU["Consolidation<br/>moyenne horaire · fusion · taux"]
        TR --> QA --> FU
    end

    OUT[("Chargement<br/>data/processed<br/>CSV consolidé")]
    GR[["Graphiques<br/>docs/captures"]]
    SQL[("SQL<br/>PostgreSQL")]
    NOSQL[("NoSQL<br/>MongoDB")]

    HQ --> RAW
    HQ -- "producteur" --> K
    K -- "consommateur" --> FLUX
    OM --> RAW
    WP --> RAW
    RAW --> TR
    FU --> OUT
    OUT --> GR
    OUT --> SQL
    OUT --> NOSQL
    OUT -- "boto3" --> S3E[("S3 input")]
    S3E --> GL[["Crawler Glue<br/>catalogue"]]
    GL --> ATH[["Athena<br/>requête SQL"]]
    ATH --> S3S[("S3 output")]
```

Image : [`uml/architecture.png`](uml/architecture.png)

## 1. Cas d'utilisation

Qui utilise le système et pour quoi faire. L'analyste lance le pipeline et lit ses résultats ; Airflow, ou à défaut le Planificateur de tâches, le lance toutes les 6 heures. La collecte **inclut** toujours la vérification du `robots.txt` pour la source scrapée, et le recours au fichier brut de secours **étend** la collecte seulement en cas de panne.

```mermaid
flowchart LR
    Analyste(["👤 Analyste"])
    Planif(["⏱ Airflow ou Planificateur<br/>toutes les 6 heures"])
    HQ[["Hydro-Québec<br/>API"]]
    OM[["Open-Meteo<br/>API"]]
    WP[["Wikipédia<br/>site web"]]

    subgraph S["Observatoire Hydro-Québec"]
        direction TB
        UC1(("Lancer le pipeline"))
        UC2(("Collecter les sources"))
        UC3(("Vérifier le robots.txt"))
        UC4(("Contrôler la qualité"))
        UC5(("Consolider les données"))
        UC6(("Consulter le résumé"))
        UC7(("Lire le journal"))
        UC8(("Utiliser le fichier<br/>brut de secours"))
        UC9(("Publier la demande<br/>dans Kafka"))
        UC10(("Consommer le flux"))
        UC11(("Lancer l'ETL sur AWS"))
    end

    Analyste --- UC1
    Analyste --- UC6
    Analyste --- UC7
    Analyste --- UC10
    Analyste --- UC11
    UC1 -. "include" .-> UC9
    Planif --- UC1
    UC1 -. "include" .-> UC2
    UC1 -. "include" .-> UC4
    UC1 -. "include" .-> UC5
    UC2 -. "include" .-> UC3
    UC8 -. "extend" .-> UC2
    UC2 --- HQ
    UC2 --- OM
    UC3 --- WP
```

Image : [`uml/cas-utilisation.png`](uml/cas-utilisation.png)

## 2. Composants et packages

Chaque package est un dossier de `src/`, nommé d'après son étape du pipeline. Le pipeline dépend de tous les autres ; seul le package `orchestration` dépend de lui, car les tâches du DAG Airflow réutilisent ses étapes `extraire()` et `transformer()`. Tous lisent leurs paramètres dans `config`, et les trois modules de collecte partagent la même exception.

```mermaid
flowchart TB
    subgraph pipeline["«point d'entrée» pipeline"]
        P["collecter() · telecharger_centrales()<br/>charger_historique_demande()<br/>executer() · main()"]
    end
    subgraph collecte["«package» collecte"]
        AD["api_demande"]
        AM["api_meteo"]
        SC["scraping_centrales"]
        RB["robots"]
        ER["erreurs<br/>ErreurCollecte"]
    end
    subgraph orchestration["«package» orchestration"]
        DG["dag_observatoire<br/>DAG Airflow"]
        DT["dag_travail_airflow<br/>exercice T1 → T2 → T3"]
        ET["etapes<br/>une fonction par tâche"]
    end
    subgraph cloud["«package» cloud"]
        AW["etl_aws<br/>S3 · Glue · Athena"]
    end
    subgraph flux["«package» flux"]
        PR["producteur<br/>Kafka"]
        CO["consommateur<br/>Kafka"]
    end
    subgraph traitement["«package» traitement"]
        TR["transformation"]
        QA["qualite"]
        FU["fusion"]
    end
    subgraph stockage["«package» stockage"]
        ST["fichiers<br/>brut JSON · CSV"]
        PE["bases<br/>SQL · NoSQL"]
    end
    subgraph sortie["«package» sortie"]
        AF["affichage"]
        GR["graphiques"]
    end
    subgraph commun["«package» commun"]
        CF["config"]
        JO["journal"]
        MO["modele<br/>Centrale"]
    end

    P --> AD & AM & SC
    P --> PR
    CO --> PE
    AW --> ST
    P --> TR & QA & FU
    P --> ST & JO & AF & GR & MO & PE
    SC --> MO
    PE --> MO
    SC --> RB
    AD & AM & SC --> ER
    AD & AM & SC & RB & QA & JO & GR & PE & PR & CO & AW --> CF
    P --> CF
    DG --> ET
    ET --> P & PR & CO & PE & AW & GR
```

Image : [`uml/composants.png`](uml/composants.png)

## 3. Modules et fonctions

Le projet est écrit en fonctions plutôt qu'en classes : chaque module est représenté ici comme une classe UML avec le stéréotype «module», et ses fonctions publiques comme des opérations. Les vraies classes sont la `Centrale` (un `NamedTuple`) et les trois exceptions du projet, qui héritent d'`Exception` : `ErreurCollecte` pour la collecte, `ErreurAWS` pour le nuage et `ErreurEtape` pour les tâches Airflow. Les modules `dag_observatoire` et `dag_travail_airflow` portent le stéréotype «DAG Airflow» : Airflow les lit pour connaître les tâches. Le premier encadre ses tâches Python, qui appellent chacune une fonction du module `etapes`, entre deux tâches Bash ; le second est l'exercice T1 → T2 → T3 du cours.

```mermaid
classDiagram
    direction TB
    class Exception
    class ErreurCollecte {
        «exception»
    }
    Exception <|-- ErreurCollecte

    class api_demande {
        «module»
        +telecharger_demande(url, timeout) dict
    }
    class api_meteo {
        «module»
        +telecharger_meteo(url, params, timeout) dict
    }
    class robots {
        «module»
        +url_robots(url) str
        +analyser_robots(texte) RobotFileParser
        +peut_collecter(url, agent) bool
    }
    class scraping_centrales {
        «module»
        +telecharger_page(url, agent, timeout) str
        +nettoyer_nombre(texte) float
        +trouver_tableau_centrales(soupe) Tag
        +extraire_centrales(html) list
    }
    class transformation {
        «module»
        +extraire_mesures(donnees) list
        +vers_dataframe(mesures) DataFrame
        +ajouter_colonnes_calendrier(df) DataFrame
        +meteo_vers_dataframe(donnees) DataFrame
    }
    class qualite {
        «module»
        +retirer_doublons(df) DataFrame
        +signaler_trous(df) int
        +signaler_variations_brusques(df, seuil_mw) DataFrame
        +controler_qualite(df, seuil_mw) DataFrame
    }
    class fusion {
        «module»
        +demande_par_heure(df) DataFrame
        +fusionner(demande_horaire, meteo) DataFrame
        +ajouter_taux_utilisation(df, capacite_mw) DataFrame
    }
    class fichiers {
        «module»
        +formater_date_fichier(moment) str
        +sauvegarder_json(donnees, dossier, prefixe, moment) Path
        +lire_json(chemin) dict
        +sauvegarder_csv(df, dossier, prefixe, moment) Path
        +dernier_fichier(dossier, prefixe) Path
    }
    class graphiques {
        «module»
        +tracer_profil_horaire(df, dossier) Path
        +tracer_demande_temperature(df, dossier) Path
        +tracer_chronologie(df, dossier) Path
        +generer_graphiques(df, dossier) list
    }
    class Centrale {
        «NamedTuple»
        +nom str
        +puissance_mw float
        +type str
        +mise_en_service str
        +region str
        +vers_dict() dict
        +depuis_dict(donnees)$ Centrale
    }
    class NamedTuple
    NamedTuple <|-- Centrale
    class bases {
        «module»
        +vers_enregistrements(df) list
        +connecter_sql(parametres) Connection
        +enregistrer_sql(df, centrales, parametres) int
        +lire_sql(requete, parametres_requete, parametres) DataFrame
        +connecter_mongodb(uri, base) Database
        +enregistrer_nosql(df, centrales, base) int
        +enregistrer_dans_les_bases(df, centrales, parametres_sql, base_nosql)
    }
    class etl_aws {
        «module»
        +creer_bucket(s3, nom, region)
        +deposer_csv(s3, chemin_csv, bucket) str
        +preparer_crawler(glue, bucket, base, nom, role)
        +lancer_crawler(glue, nom, attendre, delai_max)
        +interroger_athena(athena, requete, base, bucket_sortie) DataFrame
        +publier_resultat(s3, identifiant, bucket_sortie) str
        +executer_etl_aws(chemin_csv, s3, glue, athena) DataFrame
        +main() int
    }
    class ErreurAWS
    Exception <|-- ErreurAWS
    etl_aws ..> ErreurAWS : lève
    etl_aws ..> fichiers
    class producteur {
        «module»
        +creer_producteur(serveurs) KafkaProducer
        +vers_messages(demande) list
        +publier_demande(demande, producteur, sujet) int
        +diffuser_demande(demande, serveurs) int
    }
    class consommateur {
        «module»
        +creer_consommateur(serveurs, sujet, groupe) KafkaConsumer
        +consommer(consommateur, base, collection) int
        +main() int
    }
    class pipeline {
        «point d'entrée»
        +collecter(nom, telecharger, prefixe, dossier) dict
        +telecharger_centrales() list
        +charger_historique_demande(dossier) DataFrame
        +extraire() tuple
        +transformer(meteo_brute, centrales) tuple
        +executer() tuple
        +main() int
    }

    api_demande ..> ErreurCollecte : lève
    api_meteo ..> ErreurCollecte : lève
    scraping_centrales ..> ErreurCollecte : lève
    scraping_centrales ..> robots : utilise
    pipeline ..> api_demande
    pipeline ..> api_meteo
    pipeline ..> scraping_centrales
    pipeline ..> transformation
    pipeline ..> qualite
    pipeline ..> fusion
    pipeline ..> fichiers
    pipeline ..> graphiques
    pipeline ..> bases
    pipeline ..> producteur
    consommateur ..> bases
    scraping_centrales ..> Centrale : crée
    bases ..> Centrale : enregistre
    pipeline ..> ErreurCollecte : rattrape
    class etapes {
        «module»
        +lire_dernier_brut(prefixe, dossier) dict
        +lire_centrales(dossier) list
        +lire_consolide(chemin_csv) DataFrame
        +extraire()
        +transformer() str
        +charger(chemin_csv)
        +dessiner(chemin_csv) list
        +publier_aws(chemin_csv) bool
        +diffuser() bool
        +consommer() bool
    }
    class ErreurEtape
    Exception <|-- ErreurEtape
    class dag_observatoire {
        «DAG Airflow»
        +debut BashOperator
        +extraire() · transformer() str
        +charger(chemin_csv) · dessiner(chemin_csv)
        +publier_aws(chemin_csv)
        +diffuser() · consommer()
        +fin BashOperator
        +sauter_si(rien_a_faire, raison)
    }
    class dag_travail_airflow {
        «DAG Airflow»
        +tache1 BashOperator
        +collecter() str
        +imprimer() str
        +tache3 BashOperator
    }
    dag_observatoire ..> etapes : une tâche par fonction
    etapes ..> ErreurEtape : lève
    etapes ..> pipeline : extraire · transformer
    etapes ..> bases : charger
    etapes ..> etl_aws : publier_aws
    etapes ..> producteur : diffuser
    etapes ..> consommateur : consommer
    etapes ..> graphiques : dessiner
```

Image : [`uml/classes.png`](uml/classes.png)

## 4. Séquence d'une exécution

Le déroulement de `python -m src.pipeline`, avec les deux chemins possibles pour chaque source : la collecte réussie, et la panne avec ou sans fichier de secours.

```mermaid
sequenceDiagram
    autonumber
    actor A as Analyste ou Planificateur
    participant P as pipeline
    participant C as collecte
    participant S as fichiers
    participant Q as qualite
    participant F as fusion
    participant K as Kafka
    participant B as bases
    participant G as graphiques

    A->>P: python mod_main.py
    loop Pour chaque source : demande, météo, centrales
        P->>C: télécharger()
        alt Collecte réussie
            C-->>P: données
            P->>S: sauvegarder_json()
        else ErreurCollecte
            C-->>P: erreur
            P->>S: dernier_fichier()
            alt Fichier de secours trouvé
                S-->>P: dernier fichier brut
                Note over P: WARNING dans le journal
            else Aucun secours
                P-->>A: CRITICAL · code de sortie 1
            end
        end
    end
    P->>S: lire tous les fichiers bruts de demande
    P->>K: diffuser_demande() · une mesure par message
    P->>Q: controler_qualite(historique)
    Q-->>P: doublons retirés, trous et anomalies signalés
    P->>F: demande_par_heure() puis fusionner()
    P->>F: ajouter_taux_utilisation(capacité)
    F-->>P: tableau horaire consolidé
    P->>S: sauvegarder_csv()
    P->>B: enregistrer_dans_les_bases(tableau, centrales)
    Note over B: PostgreSQL et MongoDB dans Docker · une base absente est sautée
    P->>G: generer_graphiques(tableau)
    alt Graphiques réussis
        G-->>P: 3 images PNG dans docs/captures
    else Erreur de tracé
        G-->>P: exception
        Note over P: ERROR dans le journal, le CSV reste valide
    end
    P-->>A: résumé · code de sortie 0
```

Image : [`uml/sequence.png`](uml/sequence.png)

## 5. Activité : le contrôle de qualité

Les décisions prises pour chaque mesure de l'historique. Aucune branche ne supprime une mesure : elles l'annotent.

```mermaid
flowchart TD
    D([Historique de la demande]) --> T[Trier par date]
    T --> DD{Même date<br/>plusieurs fois ?}
    DD -- oui --> K[Garder la valeur<br/>collectée en dernier]
    DD -- non --> TR
    K --> TR{Écart avec la mesure<br/>précédente &gt; 15 min ?}
    TR -- oui --> W1[WARNING : trou<br/>variation non calculée]
    TR -- non --> V[Calculer la variation]
    V --> S{Variation &gt;<br/>2 000 MW ?}
    S -- oui --> A[anomalie = vrai<br/>WARNING]
    S -- non --> N[anomalie = faux]
    W1 --> N
    A --> F([Mesure conservée et annotée])
    N --> F
```

Image : [`uml/activite-qualite.png`](uml/activite-qualite.png)

## 6. Déploiement

Où chaque pièce s'exécute. Le pipeline tourne sur un poste Windows, lancé par Airflow ou par le Planificateur de tâches, et appelle trois services en HTTPS. Les bases et Kafka tournent dans des conteneurs Docker. Le code part sur GitHub, où la chaîne CI le vérifie à chaque push. Pendant une session Learner Lab, `python mod_main.py aws` envoie le tableau consolidé vers S3, puis Glue et Athena. Airflow, dans son propre conteneur, peut remplacer le Planificateur de tâches : son DAG appelle les mêmes étapes Python, qui écrivent dans PostgreSQL et MongoDB avec psycopg et pymongo, et garde son historique dans une base PostgreSQL à part.

```mermaid
flowchart LR
    subgraph PC["«appareil» Poste Windows"]
        direction TB
        TS["«service» Planificateur de tâches<br/>toutes les 6 heures"]
        PY["«environnement» Python .venv<br/>mod_main.py"]
        RAW[("data/raw<br/>JSON")]
        PROC[("data/processed<br/>CSV")]
        LOG[("logs/pipeline.log")]
        CAP[("docs/captures<br/>PNG")]
        SQL[("«conteneur Docker»<br/>PostgreSQL 16")]
        MDB[("«conteneur Docker»<br/>MongoDB 7")]
        KF["«conteneur Docker»<br/>Kafka + Zookeeper"]
        AF["«conteneur Docker»<br/>Airflow 3 · DAG toutes les 6 heures"]
        AFDB[("«conteneur Docker»<br/>PostgreSQL d'Airflow")]
        TS -- "python.exe mod_main.py" --> PY
        PY --> RAW & PROC & LOG & CAP
        PY -- ".env" --> SQL
        PY -- ".env" --> MDB
        PY -- "localhost:9092" --> KF
        AF --> RAW & PROC
        AF -- "psycopg · pymongo" --> SQL & MDB
        AF -- "kafka:29092" --> KF
        AF -- métadonnées --> AFDB
    end
    subgraph Web["«nuage» Internet"]
        HQ["hydroquebec.com<br/>HTTPS · JSON"]
        OM["api.open-meteo.com<br/>HTTPS · JSON"]
        WP["fr.wikipedia.org<br/>HTTPS · HTML"]
    end
    subgraph GH["«nuage» GitHub"]
        REPO[("Dépôt Git")]
        CI["GitHub Actions<br/>flake8 · pytest · docker build"]
        REPO -- déclenche --> CI
    end
    subgraph AWS["«nuage» AWS Learner Lab · us-east-1"]
        S3I[("S3 input")]
        GL["Glue · Athena"]
        S3O[("S3 output")]
        S3I --> GL --> S3O
    end
    PY -- HTTPS --> HQ & OM & WP
    PC -- "git push" --> REPO
    PROC -- "boto3 · mod_main.py aws" --> S3I
```

Image : [`uml/deploiement.png`](uml/deploiement.png)
