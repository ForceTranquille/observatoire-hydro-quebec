# Workflow du processus de collecte

L'énoncé demande de décrire le processus par une notation et un workflow, avant le code. Ce document le fait.

## Notation

Un organigramme (*flowchart*) inspiré de BPMN, dessiné en Mermaid :

| Symbole | Sens |
|---|---|
| Ovale | Début ou fin du processus |
| Rectangle | Tâche |
| Losange | Décision, avec ses deux sorties « oui » et « non » |
| Cylindre | Stockage : fichier ou base de données |
| Rectangle à double bord | Sous-processus, détaillé dans un cadre |

## Workflow

```mermaid
flowchart TD
    A([Début : comprendre la demande<br/>d'électricité au Québec]) --> B[Définir les besoins en données<br/>besoins-donnees.md]
    B --> C[[Collecte des trois sources]]

    subgraph COL["Sous-processus : collecte d'une source"]
        direction TB
        C1{Scraping ?}
        C2{robots.txt<br/>autorise ?}
        C3[Pause aléatoire<br/>13, 15 ou 18 s]
        C4[Requête HTTP<br/>User-Agent identifié]
        C5{Réponse<br/>valide ?}
        C6[(Zone brute<br/>data/raw · JSON daté)]
        C7{Fichier brut<br/>de secours ?}
        C1 -- oui --> C2
        C2 -- oui --> C3 --> C4
        C1 -- non --> C4
        C4 --> C5
        C5 -- oui --> C6
        C5 -- non --> C7
        C2 -- non --> C7
        C7 -- oui --> C6
    end

    C --> C1
    C7 -- non --> X([Fin : arrêt, code de sortie 1])
    C6 --> K[(Kafka<br/>sujet hydro-quebec.demande)]
    K -. consommateur .-> KM[(MongoDB<br/>demande_flux)]
    C6 --> D[Typage en DataFrame]
    D --> E[Contrôle de qualité<br/>doublons · trous · variations]
    E --> F[Consolidation<br/>moyenne horaire · fusion · taux]
    F --> G[(CSV consolidé<br/>data/processed)]
    G --> H[(Base SQL<br/>PostgreSQL)]
    G --> I[(Base NoSQL<br/>MongoDB)]
    G --> J[Graphiques<br/>PNG et GIF animés]
    G -. session Learner Lab .-> S3[(S3 input)]
    S3 --> GA[Crawler Glue<br/>requête Athena]
    GA --> S3O[(S3 output)]
    J --> Z([Fin : code de sortie 0])
```

Image : [`workflow/workflow.png`](workflow/workflow.png)

## Lecture

1. **Besoins.** Le domaine, la question de recherche et les données nécessaires sont fixés avant toute ligne de code ([besoins en données](besoins-donnees.md)).
2. **Collecte, source par source.** Pour la source scrapée, le `robots.txt` est lu d'abord ; s'il refuse, aucune requête n'est envoyée vers la page. Sinon, une pause de 13, 15 ou 18 secondes, tirée au hasard, sépare les deux requêtes vers le même site. Les API sont appelées directement.
3. **Zone brute.** Chaque réponse valide est sauvegardée telle quelle dans un fichier JSON daté.
4. **Flux.** Chaque mesure de demande est aussi publiée dans Kafka ; un consommateur indépendant la range dans MongoDB, à son rythme.
5. **Secours.** Si une source ne répond pas, ou répond mal, le pipeline reprend son dernier fichier brut. S'il n'en existe aucun, il s'arrête avec le code de sortie 1.
6. **Transformation.** Typage en DataFrame, contrôle de qualité qui signale sans supprimer, puis consolidation des trois sources en un tableau horaire.
7. **Chargement.** Le tableau est écrit en CSV, puis enregistré dans une base SQL et une base NoSQL ; les graphiques sont redessinés, en image fixe et en animation.
8. **Nuage.** Pendant une session AWS Learner Lab, le CSV est déposé dans S3, catalogué par un crawler Glue et interrogé avec Athena ; le résultat est publié dans un second bucket.

Le code suit ce schéma pas à pas : `src/pipeline.py`, fonctions `extraire()`, `transformer()` et `executer()`. Toutes les 6 heures, Airflow déroule le même workflow, découpé en tâches : voir le [DAG](guide-technique.md#17-orchestration-avec-airflow) et [le cours et le TP](cours-et-tp.md).
