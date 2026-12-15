# `src/collecte/api_demande.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 53 lignes · [le fichier dans le dépôt](../../src/collecte/api_demande.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import logging</code> | Le module de journalisation. |
| 3 | <code>import requests</code> | requests, la bibliothèque qui envoie les requêtes HTTP. |
| 5 | <code>from src.config import URL_DEMANDE, TIMEOUT_SECONDES</code> | Importe l'adresse de la source et le délai maximal, définis dans config.py. |
| 6 | <code>from src.collecte.erreurs import ErreurCollecte</code> | Importe l'exception du projet. |
| 8 | <code>log = logging.getLogger(__name__)</code> | Crée le journal de ce module. \_\_name\_\_ vaut « src.collecte.api\_demande » : on sait d'où vient chaque message. |
| 12 | <code>def _erreur(message):</code> | Une petite fonction utilitaire. Le \_ au début du nom signale qu'elle est interne au module. |
| 13 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Écrit l&#x27;erreur dans le journal et retourne l&#x27;exception correspondante.&quot;&quot;&quot;</code> | Docstring. |
| 14 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.error(message)</code> | Écrit le message d'erreur dans le journal… |
| 15 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return ErreurCollecte(message)</code> | …et retourne l'exception, sans la lever : c'est l'appelant qui écrit raise. On évite ainsi de répéter ces deux lignes partout. |
| 18 | <code>def telecharger_demande(url=URL_DEMANDE, timeout=TIMEOUT_SECONDES):</code> | La fonction de collecte. L'adresse et le délai ont des valeurs par défaut ; les tests peuvent en passer d'autres. |
| 19 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Télécharge le JSON de la demande d&#x27;électricité et le retourne en dictionnaire.&quot;&quot;&quot;</code> | Docstring : la fonction retourne un dictionnaire Python. |
| 20 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Téléchargement de la demande : %s&quot;, url)</code> | Note dans le journal l'adresse interrogée. %s est remplacé par url. |
| 22 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 1. Envoyer la requête</code> | Commentaire : étape 1 sur 4. |
| 23 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | try ouvre un bloc dont on veut rattraper les erreurs. |
| 24 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reponse = requests.get(url, timeout=timeout)</code> | Envoie la requête GET. timeout coupe l'attente après 30 secondes. |
| 25 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.Timeout as erreur:</code> | Cas 1 : le site n'a pas répondu à temps. |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Délai dépassé ({timeout} s) pour {url}&quot;) from erreur</code> | On lève ErreurCollecte avec un message clair. « from erreur » garde l'erreur d'origine attachée, utile pour déboguer. |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.RequestException as erreur:</code> | Cas 2 : toute autre erreur réseau (pas d'Internet, adresse introuvable…). RequestException est la classe mère de toutes les erreurs de requests. |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Impossible de joindre {url} : {erreur}&quot;) from erreur</code> | Même traitement, avec le détail de l'erreur. |
| 30 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 2. Vérifier le code de statut HTTP</code> | Commentaire : étape 2. |
| 31 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if reponse.status_code != 200:</code> | 200 veut dire « OK ». Tout autre code (404 introuvable, 500 erreur du serveur…) est un échec. |
| 32 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Réponse HTTP {reponse.status_code} pour {url}&quot;)</code> | On lève l'erreur en indiquant le code reçu. |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 3. Décoder le JSON</code> | Commentaire : étape 3. |
| 35 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Nouveau bloc try. |
| 36 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;donnees = reponse.json()</code> | Transforme le texte JSON de la réponse en dictionnaire Python. |
| 37 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except ValueError as erreur:</code> | Si le texte n'est pas du JSON (une page HTML d'erreur, par exemple), json() lève ValueError. |
| 38 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;Le contenu reçu n&#x27;est pas du JSON valide&quot;) from erreur</code> | On la transforme en ErreurCollecte. |
| 40 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# 4. Vérifier que la structure attendue est là</code> | Commentaire : étape 4. |
| 41 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if &quot;details&quot; not in donnees:</code> | Vérifie que la clé « details », qui contient les mesures, est bien présente. Si Hydro-Québec change son format, on le sait tout de suite. |
| 42 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;La clé &#x27;details&#x27; est absente du JSON reçu&quot;)</code> | Sinon, erreur claire. |
| 44 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Réponse reçue : %d créneaux&quot;, len(donnees[&quot;details&quot;]))</code> | Tout s'est bien passé : on note le nombre de créneaux de 15 minutes reçus. |
| 45 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return donnees</code> | Retourne le dictionnaire complet. |
| 48 | <code>if __name__ == &quot;__main__&quot;:</code> | Bloc exécuté seulement avec python -m src.collecte.api\_demande : un test manuel du module. |
| 49 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.journal import configurer_journal</code> | Import fait ici, et non en haut, car il ne sert qu'au test manuel. |
| 51 | <code>&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Prépare le journal. |
| 52 | <code>&nbsp;&nbsp;&nbsp;&nbsp;donnees = telecharger_demande()</code> | Télécharge la demande. |
| 53 | <code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Première mesure :&quot;, donnees[&quot;details&quot;][0])</code> | Affiche la première mesure pour vérifier le format à l'œil. |
