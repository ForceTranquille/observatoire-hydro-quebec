# Besoins en données

## Domaine et thème

| | |
|---|---|
| **Domaine** | L'énergie électrique au Québec |
| **Thème** | La demande d'électricité selon l'heure de la journée et la température |
| **Question de recherche** | Comment la demande varie-t-elle selon l'heure et la température, et quelle part de la capacité de production les pointes représentent-elles ? |
| **Utilisation future** | Le tableau consolidé servira de base à un modèle de prévision de la demande, dans un cours suivant |

## Ce qu'il faut savoir pour répondre

| Besoin | Champs utiles | Source | Granularité | Accès | Format |
|---|---|---|---|---|---|
| Demande d'électricité du Québec | date, demande totale (MW) | Hydro-Québec, données ouvertes | 15 minutes, fenêtre glissante de 48 heures | API REST ouverte | JSON |
| Température | date, température à 2 m (°C) | Open-Meteo, Montréal | 1 heure, 7 jours passés et le jour courant | API REST ouverte, sans clé | JSON |
| Capacité de production | nom, puissance (MW), type, mise en service, région | Wikipédia, liste des centrales hydroélectriques | Instantané | Web scraping, aucune API | HTML |

## Pourquoi ces trois sources

- **La demande** est la variable à expliquer. Hydro-Québec ne garde que 48 heures : il faut la collecter régulièrement pour bâtir un historique.
- **La température** est le facteur externe le plus lié au chauffage électrique, qui domine la consommation d'hiver au Québec.
- **La capacité installée** permet de mettre la pointe en perspective : 28 000 MW, c'est quelle part de ce que le réseau peut produire ?

## Données écartées

| Source envisagée | Raison |
|---|---|
| Pannes en cours d'Hydro-Québec | Utile pour un autre thème, sans lien direct avec la demande |
| Température de plusieurs villes | Plus juste, mais Montréal suffit pour une première version ; c'est noté dans les limites |
| Production par filière (éolien, thermique) | Pas de source ouverte à jour au pas horaire |

## Livrable attendu

Un tableau horaire consolidé, une ligne par heure, décrit dans le [README](../README.md#livrable) : date, demande, nombre de mesures, anomalie, température, taux d'utilisation, heure, jour et type de jour.
