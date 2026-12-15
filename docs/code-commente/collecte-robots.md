# `src/collecte/robots.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 54 lignes · [le fichier dans le dépôt](../../src/collecte/robots.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import logging</code> | Le module de journalisation. |
| 2 | <code>from urllib.parse import urlparse</code> | urlparse découpe une adresse web en morceaux (protocole, site, chemin). |
| 3 | <code>from urllib.robotparser import RobotFileParser</code> | RobotFileParser, de la bibliothèque standard, sait lire les règles d'un robots.txt. |
| 5 | <code>import requests</code> | requests, pour télécharger le robots.txt. |
| 7 | <code>from src.config import TIMEOUT_SECONDES, USER_AGENT</code> | Le délai maximal et l'identité du robot. |
| 10 | <code>log = logging.getLogger(__name__)</code> | Le journal de ce module. |
| 13 | <code>def url_robots(url):</code> | Fonction qui trouve l'adresse du robots.txt d'un site. |
| 14 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Construit l&#x27;adresse du robots.txt du site qui héberge l&#x27;URL.&quot;&quot;&quot;</code> | Docstring. |
| 15 | <code>&nbsp;&nbsp;&nbsp;&nbsp;parties = urlparse(url)</code> | Découpe l'adresse. Pour https://fr.wikipedia.org/wiki/…, scheme vaut « https » et netloc « fr.wikipedia.org ». |
| 16 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return f&quot;{parties.scheme}://{parties.netloc}/robots.txt&quot;</code> | Le robots.txt est toujours à la racine du site : https://fr.wikipedia.org/robots.txt. |
| 19 | <code>def analyser_robots(texte):</code> | Fonction qui prépare l'analyseur à partir du texte du robots.txt. |
| 20 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Transforme le contenu d&#x27;un robots.txt en analyseur prêt à interroger.&quot;&quot;&quot;</code> | Docstring. |
| 21 | <code>&nbsp;&nbsp;&nbsp;&nbsp;analyseur = RobotFileParser()</code> | Crée un analyseur vide. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;analyseur.parse(texte.splitlines())</code> | Lui donne les lignes du fichier. splitlines() découpe le texte ligne par ligne. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return analyseur</code> | Retourne l'analyseur, prêt à répondre à « ai-je le droit ? ». |
| 26 | <code>def peut_collecter(url, agent=USER_AGENT):</code> | La fonction principale : a-t-on le droit de collecter cette adresse ? |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Retourne True seulement si le robots.txt du site autorise la collecte de l&#x27;URL.&quot;&quot;&quot;</code> | Docstring : elle retourne True seulement si c'est autorisé. |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;adresse = url_robots(url)</code> | Calcule l'adresse du robots.txt. |
| 30 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Bloc try. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reponse = requests.get(adresse, headers={&quot;User-Agent&quot;: agent}, timeout=TIMEOUT_SECONDES)</code> | Télécharge le robots.txt en s'identifiant avec le User-Agent du projet. |
| 32 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.RequestException:</code> | Si le site est injoignable… |
| 33 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;log.warning(&quot;robots.txt injoignable (%s) : collecte refusée par prudence&quot;, adresse)</code> | …on écrit un avertissement… |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return False</code> | …et on refuse par prudence : dans le doute, on ne collecte pas. |
| 36 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if reponse.status_code == 404:</code> | 404 : le site n'a pas de robots.txt. |
| 37 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Aucun robots.txt sur %s : aucune restriction déclarée&quot;, adresse)</code> | On le note… |
| 38 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return True</code> | …et on autorise : aucune restriction n'est déclarée. |
| 40 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if reponse.status_code != 200:</code> | Tout autre code (403 interdit, 500…) : |
| 41 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;log.warning(&quot;robots.txt répond %d (%s) : collecte refusée par prudence&quot;, reponse.status_code, adresse)</code> | on le note en avertissement… |
| 42 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return False</code> | …et on refuse par prudence. |
| 44 | <code>&nbsp;&nbsp;&nbsp;&nbsp;autorise = analyser_robots(reponse.text).can_fetch(agent, url)</code> | Le robots.txt a été reçu : on l'analyse et on demande si notre robot (agent) peut lire cette adresse (url). |
| 45 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;robots.txt de %s : collecte %s&quot;, urlparse(url).netloc, &quot;autorisée&quot; if autorise else &quot;interdite&quot;)</code> | Note la réponse dans le journal. L'expression conditionnelle choisit le mot « autorisée » ou « interdite ». |
| 46 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return autorise</code> | Retourne True ou False. |
| 49 | <code>if __name__ == &quot;__main__&quot;:</code> | Test manuel du module. |
| 50 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.config import URL_CENTRALES</code> | Importe l'adresse de la page des centrales. |
| 51 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.journal import configurer_journal</code> | Importe la préparation du journal. |
| 53 | <code>&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Prépare le journal. |
| 54 | <code>&nbsp;&nbsp;&nbsp;&nbsp;peut_collecter(URL_CENTRALES)</code> | Vérifie la page des centrales ; le résultat s'affiche dans le journal. |
