# `src/collecte/api_meteo.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 59 lignes · [le fichier dans le dépôt](../../src/collecte/api_meteo.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import logging</code> | Le module de journalisation. |
| 3 | <code>import requests</code> | requests, pour les requêtes HTTP. |
| 5 | <code>from src.collecte.erreurs import ErreurCollecte</code> | L'exception du projet. |
| 6 | <code>from src.config import PARAMS_METEO, TIMEOUT_SECONDES, URL_METEO</code> | Les paramètres de la source météo, définis dans config.py. |
| 9 | <code>log = logging.getLogger(__name__)</code> | Le journal de ce module. |
| 12 | <code>def _erreur(message):</code> | Même fonction utilitaire que dans api\_demande. |
| 13 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Écrit l&#x27;erreur dans le journal et retourne l&#x27;exception correspondante.&quot;&quot;&quot;</code> | Docstring. |
| 14 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.error(message)</code> | Écrit le message dans le journal… |
| 15 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return ErreurCollecte(message)</code> | …et retourne l'exception, que l'appelant lèvera. |
| 18 | <code>def telecharger_meteo(url=URL_METEO, params=PARAMS_METEO, timeout=TIMEOUT_SECONDES):</code> | La fonction de collecte, avec l'adresse, les paramètres et le délai par défaut. |
| 19 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Télécharge la température horaire et retourne la réponse en dictionnaire.&quot;&quot;&quot;</code> | Docstring. |
| 20 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Téléchargement de la météo : %s&quot;, url)</code> | Note l'adresse interrogée. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 1. Envoyer la requête, avec les paramètres</code> | Commentaire : étape 1. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Bloc try. |
| 24 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reponse = requests.get(url, params=params, timeout=timeout)</code> | params=params : requests ajoute les paramètres à l'adresse (latitude, longitude, fuseau…). |
| 25 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.Timeout as erreur:</code> | Délai dépassé… |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Délai dépassé ({timeout} s) pour {url}&quot;) from erreur</code> | …erreur claire. |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.RequestException as erreur:</code> | Autre erreur réseau… |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Impossible de joindre {url} : {erreur}&quot;) from erreur</code> | …erreur claire avec le détail. |
| 30 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 2. Vérifier le code de statut HTTP</code> | Commentaire : étape 2. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if reponse.status_code != 200:</code> | Le code HTTP doit être 200. |
| 32 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Réponse HTTP {reponse.status_code} pour {url}&quot;)</code> | Sinon, erreur. |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 3. Décoder le JSON</code> | Commentaire : étape 3. |
| 35 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Bloc try. |
| 36 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;donnees = reponse.json()</code> | Décode le JSON. |
| 37 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except ValueError as erreur:</code> | Contenu qui n'est pas du JSON… |
| 38 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;Le contenu reçu n&#x27;est pas du JSON valide&quot;) from erreur</code> | …erreur claire. |
| 40 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 4. Vérifier la structure : deux listes parallèles de même longueur</code> | Commentaire : la météo arrive en deux listes parallèles, les heures et les températures. |
| 41 | <code>&nbsp;&nbsp;&nbsp;&nbsp;horaire = donnees.get(&quot;hourly&quot;, {})</code> | Récupère la partie « hourly ». .get(…, {}) retourne un dictionnaire vide si elle manque, au lieu de planter. |
| 42 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if &quot;time&quot; not in horaire or &quot;temperature_2m&quot; not in horaire:</code> | Les deux listes doivent exister… |
| 43 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;Les listes &#x27;hourly.time&#x27; et &#x27;hourly.temperature_2m&#x27; sont absentes du JSON reçu&quot;)</code> | …sinon, erreur. |
| 45 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if len(horaire[&quot;time&quot;]) != len(horaire[&quot;temperature_2m&quot;]):</code> | Les deux listes doivent avoir la même longueur, sinon on associerait une température à la mauvaise heure. |
| 46 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;Les listes d&#x27;heures et de températures n&#x27;ont pas la même longueur&quot;)</code> | Sinon, erreur. |
| 48 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Réponse reçue : %d heures&quot;, len(horaire[&quot;time&quot;]))</code> | Note le nombre d'heures reçues. |
| 49 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return donnees</code> | Retourne le dictionnaire. |
| 52 | <code>if __name__ == &quot;__main__&quot;:</code> | Test manuel du module. |
| 53 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.journal import configurer_journal</code> | Import du journal pour ce test. |
| 55 | <code>&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Prépare le journal. |
| 56 | <code>&nbsp;&nbsp;&nbsp;&nbsp;donnees = telecharger_meteo()</code> | Télécharge la météo. |
| 57 | <code>&nbsp;&nbsp;&nbsp;&nbsp;horaire = donnees[&quot;hourly&quot;]</code> | Récupère la partie horaire. |
| 58 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for heure, temperature in list(zip(horaire[&quot;time&quot;], horaire[&quot;temperature_2m&quot;]))[:5]:</code> | zip associe chaque heure à sa température ; [:5] garde les 5 premières paires. |
| 59 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(heure, temperature, &quot;°C&quot;)</code> | Affiche l'heure et la température. |
