# Éthique et conformité de la collecte

Les règles que le projet s'impose avant et pendant chaque requête vers un site externe. Elles sont appliquées par le code et vérifiées par des tests.

## Règles appliquées

| Règle | Application | Où dans le code |
|---|---|---|
| Lire le `robots.txt` avant de scraper | Aucune requête vers la page tant que le `robots.txt` ne l'autorise pas | `collecte/robots.py`, `peut_collecter()` |
| Interpréter prudemment le `robots.txt` | 200 : règles appliquées · 404 : aucune restriction déclarée · autre code ou site injoignable : refus par prudence | `peut_collecter()` |
| Respecter un refus | La page refusée n'est jamais demandée ; le pipeline se rabat sur le dernier fichier brut, s'il existe | `telecharger_page()`, `collecter()` |
| Espacer les requêtes | Pause de 13, 15 ou 18 secondes, tirée au hasard, entre le `robots.txt` et la page | `pause_aleatoire()` |
| S'identifier | `User-Agent` avec le nom du projet et un moyen de contact | `config.USER_AGENT` |
| Rester honnête | Pas de proxy ni d'adresse IP tournante pour échapper à un blocage : un robot bloqué s'arrête | Choix documenté |
| Limiter la fréquence | Quatre exécutions par jour au plus, une seule requête par source | DAG Airflow `0 */6 * * *` (ou Planificateur de tâches Windows) |
| Ne garder que l'utile | Cinq champs par centrale, la demande totale, la température | `COLONNES_UTILES`, `extraire_mesures()` |
| Protéger les personnes | Aucune donnée personnelle : rien à anonymiser avant une jointure | — |
| Citer les sources et respecter les licences | Hydro-Québec (CC BY-NC 4.0, usage non commercial), Wikipédia (CC BY-SA 4.0), Open-Meteo (CC BY 4.0) | README, section Les trois sources |
| Aucun secret dans le dépôt | Les mots de passe de PostgreSQL et MongoDB vivent dans `.env`, ignoré par Git ; les identifiants AWS restent dans le profil de l'utilisateur | `.gitignore`, `.env.example` |

## Verdicts observés

| Site | Ressource | Méthode | Décision |
|---|---|---|---|
| `www.hydroquebec.com` | `demande.json` | API, fichier de données ouvertes publié pour être réutilisé | Collecté |
| `api.open-meteo.com` | API Forecast | API publique, conditions d'utilisation : usage non commercial, moins de 10 000 appels par jour | Collecté |
| `fr.wikipedia.org` | Liste des centrales hydroélectriques au Québec | Scraping, `robots.txt` vérifié à chaque exécution et consigné dans `logs/pipeline.log` | Collecté tant que le `robots.txt` l'autorise |

## Pourquoi 13, 15 ou 18 secondes

Une pause courte et fixe ressemble à un robot agressif. Une pause longue, choisie au hasard parmi trois valeurs, répartit la charge, évite un rythme mécanique et laisse le serveur répondre aux visiteurs humains. Elle ne s'applique qu'entre deux requêtes vers le même site, jamais avant la première.

## Limites

- Le `robots.txt` exprime la politique d'un site ; il ne remplace ni ses conditions d'utilisation, ni la licence des données.
- Les API ne sont pas soumises au `robots.txt` : leurs conditions d'utilisation ont été lues à la place.
