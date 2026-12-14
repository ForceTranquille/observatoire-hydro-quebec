# Approche 2 : collecter avec un outil ou un agent IA

L'énoncé demande deux approches. L'approche 1 est le code Python de ce dépôt. L'approche 2 confie tout ou partie de la collecte à un outil ou à un agent IA. Cette page compare les deux à partir d'essais réels.

## Essais réalisés

| Date | Tâche demandée à l'agent | Résultat observé |
|---|---|---|
| 24 nov. 2026 | Lire `demande.json` d'Hydro-Québec | Réussi : l'agent a décrit la structure (une liste `details` de mesures aux 15 minutes, la valeur dans `valeurs.demandeTotal`, les créneaux futurs vides) |
| 24 nov. 2026 | Proposer un collecteur Python | Réussi : le squelette a servi de point de départ, puis le code a été réécrit et testé (`src/collecte/api_demande.py`) |
| 24 nov. 2026 | Lire le `robots.txt` du site | Refusé par l'outil : l'agent n'a pas pu vérifier la politique du site |
| 28 nov. 2026 | Interroger l'API Explore de `donnees.hydroquebec.com` | Refusé par l'outil : domaine hors de sa liste autorisée |
| — | Collecter toutes les 6 heures pour bâtir un historique | Impossible : l'agent ne tourne pas en continu |

## Comparaison

| Critère | Approche 1 : Python | Approche 2 : agent IA |
|---|---|---|
| Mise en route | Écrire, tester et documenter du code | Une consigne suffit |
| Reproductibilité | Même commande, même résultat ; 133 tests automatisés | Dépend de l'outil, de la session et de la formulation |
| Respect du `robots.txt` | Vérifié par le code avant chaque scraping | Non garanti : l'outil peut refuser ou ignorer la règle |
| Collecte régulière | Toutes les 6 heures, par le Planificateur de tâches | Impossible sans intervention humaine |
| Contrôle de qualité | Règles explicites, testées sur des cas réels | Un résumé peut tronquer ou arrondir sans le dire |
| Meilleur usage | Le pipeline de production | Explorer vite une source inconnue, générer un premier squelette |

## Conclusion

Les deux approches se complètent. L'agent a fait gagner du temps pour **découvrir** la structure d'une source et écrire un premier jet. Le code Python, lui, **exécute** la collecte : il respecte le `robots.txt`, tourne sans surveillance, garde une trace de chaque collecte et peut être vérifié par des tests. La décision de collecter ou non une source n'est jamais déléguée à un agent.
