# `src/collecte/scraping_centrales.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 138 lignes · [le fichier dans le dépôt](../../src/collecte/scraping_centrales.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import logging</code> | Le module de journalisation. |
| 2 | <code>import random</code> | random, pour tirer une pause au hasard. |
| 3 | <code>import re</code> | re, les expressions régulières, pour nettoyer les nombres. |
| 4 | <code>import time</code> | time, pour faire la pause (time.sleep). |
| 6 | <code>import requests</code> | requests, pour télécharger la page. |
| 7 | <code>from bs4 import BeautifulSoup</code> | BeautifulSoup lit le HTML et permet d'y chercher des balises. |
| 9 | <code>from src.collecte.erreurs import ErreurCollecte</code> | L'exception du projet. |
| 10 | <code>from src.collecte.robots import peut_collecter</code> | La vérification du robots.txt. |
| 11 | <code>from src.config import TIMEOUT_SECONDES, URL_CENTRALES, USER_AGENT</code> | Le délai, l'adresse de la page et l'identité du robot. |
| 12 | <code>from src.modele import Centrale</code> | La classe Centrale, le modèle objet du projet. |
| 15 | <code>log = logging.getLogger(__name__)</code> | Le journal de ce module. |
| 17 | <code># Pauses vues en classe : une valeur longue tirée au hasard entre deux requêtes vers le même site</code> | Commentaire : la consigne vue en classe. |
| 18 | <code>PAUSES_SECONDES = (13, 15, 18)</code> | Les durées de pause possibles, en secondes. Un tuple, car la liste ne change jamais. |
| 20 | <code>COLONNE_NOM = &quot;Centrale hydroélectrique&quot;</code> | Le titre de la colonne qui contient le nom des centrales sur Wikipédia. |
| 21 | <code>COLONNE_PUISSANCE = &quot;Puissance (MW)&quot;</code> | Le titre de la colonne de la puissance. |
| 23 | <code># Titre de la colonne sur Wikipédia → nom de la clé dans nos données</code> | Commentaire : ce dictionnaire fait la correspondance entre la page et nos données. |
| 24 | <code>COLONNES_UTILES = {</code> | Début du dictionnaire. |
| 25 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Centrale hydroélectrique&quot;: &quot;nom&quot;,</code> | La colonne « Centrale hydroélectrique » devient la clé « nom ». |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Type&quot;: &quot;type&quot;,</code> | « Type » devient « type ». |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Puissance (MW)&quot;: &quot;puissance_mw&quot;,</code> | « Puissance (MW) » devient « puissance\_mw ». |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Mise en service&quot;: &quot;mise_en_service&quot;,</code> | « Mise en service » devient « mise\_en\_service ». |
| 29 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;Région&quot;: &quot;region&quot;,</code> | « Région » devient « region ». |
| 30 | <code>}</code> | Fin du dictionnaire. |
| 33 | <code>def _erreur(message):</code> | La même fonction utilitaire que dans les modules d'API. |
| 34 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Écrit l&#x27;erreur dans le journal et retourne l&#x27;exception correspondante.&quot;&quot;&quot;</code> | Docstring. |
| 35 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.error(message)</code> | Écrit l'erreur dans le journal… |
| 36 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return ErreurCollecte(message)</code> | …et retourne l'exception. |
| 39 | <code>def pause_aleatoire(pauses=PAUSES_SECONDES):</code> | Fonction de pause. Le paramètre permet aux tests de passer des pauses de 0 seconde. |
| 40 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Attend 13, 15 ou 18 secondes, au hasard, et retourne la durée choisie.&quot;&quot;&quot;</code> | Docstring. |
| 41 | <code>&nbsp;&nbsp;&nbsp;&nbsp;duree = random.choice(pauses)</code> | Tire une durée au hasard parmi 13, 15 et 18. |
| 42 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Pause de %d s avant la requête suivante vers le même site&quot;, duree)</code> | Note la durée choisie. |
| 43 | <code>&nbsp;&nbsp;&nbsp;&nbsp;time.sleep(duree)</code> | Attend. |
| 44 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return duree</code> | Retourne la durée, pour que les tests puissent la vérifier. |
| 47 | <code>def telecharger_page(url=URL_CENTRALES, agent=USER_AGENT, timeout=TIMEOUT_SECONDES):</code> | Télécharge la page des centrales. |
| 48 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Vérifie le robots.txt, puis télécharge le HTML de la page.&quot;&quot;&quot;</code> | Docstring : l'ordre compte, le robots.txt d'abord. |
| 49 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if not peut_collecter(url, agent):</code> | Si le robots.txt interdit la page… |
| 50 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Collecte interdite par le robots.txt pour {url}&quot;)</code> | …on lève une erreur et rien n'est téléchargé. |
| 52 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# Deux requêtes de suite vers Wikipédia (robots.txt, puis la page) : on espace la seconde</code> | Commentaire : pourquoi la pause est ici. |
| 53 | <code>&nbsp;&nbsp;&nbsp;&nbsp;pause_aleatoire()</code> | Pause de 13, 15 ou 18 secondes entre le robots.txt et la page. |
| 54 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;Téléchargement de la page : %s&quot;, url)</code> | Note l'adresse téléchargée. |
| 56 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Bloc try. |
| 57 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;reponse = requests.get(url, headers={&quot;User-Agent&quot;: agent}, timeout=timeout)</code> | Télécharge la page, en s'identifiant. |
| 58 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except requests.exceptions.RequestException as erreur:</code> | Erreur réseau… |
| 59 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Impossible de joindre {url} : {erreur}&quot;) from erreur</code> | …transformée en ErreurCollecte. |
| 61 | <code>&nbsp;&nbsp;&nbsp;&nbsp;if reponse.status_code != 200:</code> | Code HTTP différent de 200… |
| 62 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(f&quot;Réponse HTTP {reponse.status_code} pour {url}&quot;)</code> | …erreur. |
| 64 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return reponse.text</code> | Retourne le HTML de la page, sous forme de texte. |
| 67 | <code>def nettoyer_nombre(texte):</code> | Fonction qui transforme le texte d'une cellule en nombre. |
| 68 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Transforme &#x27;1 903&#x27;, &#x27;204,5&#x27; ou &#x27;5 616[2]&#x27; en nombre décimal. Retourne None si c&#x27;est impossible.&quot;&quot;&quot;</code> | Docstring, avec des exemples réels de Wikipédia. |
| 69 | <code>&nbsp;&nbsp;&nbsp;&nbsp;texte = re.sub(r&quot;\[.*?\]&quot;, &quot;&quot;, texte)</code> | Retire les notes entre crochets, comme [2]. L'expression \[.\*?\] veut dire : un crochet ouvrant, le moins de caractères possible, un crochet fermant. |
| 70 | <code>&nbsp;&nbsp;&nbsp;&nbsp;texte = texte.replace(&quot;\xa0&quot;, &quot;&quot;).replace(&quot;\u202f&quot;, &quot;&quot;).replace(&quot; &quot;, &quot;&quot;).replace(&quot;,&quot;, &quot;.&quot;)</code> | Retire les espaces (y compris les espaces insécables \xa0 et \u202f de Wikipédia) et remplace la virgule décimale par un point, pour que Python comprenne le nombre. |
| 72 | <code>&nbsp;&nbsp;&nbsp;&nbsp;try:</code> | Bloc try. |
| 73 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return float(texte)</code> | Convertit le texte en nombre décimal. |
| 74 | <code>&nbsp;&nbsp;&nbsp;&nbsp;except ValueError:</code> | Si ce n'est pas un nombre (« — » ou texte vide)… |
| 75 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return None</code> | …on retourne None au lieu de planter. |
| 78 | <code>def trouver_tableau_centrales(soupe):</code> | Fonction qui trouve le bon tableau dans la page. |
| 79 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Parcourt les tableaux de la page et retourne celui des centrales.&quot;&quot;&quot;</code> | Docstring. |
| 80 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for tableau in soupe.find_all(&quot;table&quot;, class_=&quot;wikitable&quot;):</code> | Parcourt tous les tableaux de classe « wikitable », le style des tableaux de Wikipédia. |
| 81 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;titres = [th.get_text(&quot; &quot;, strip=True) for th in tableau.find(&quot;tr&quot;).find_all(&quot;th&quot;)]</code> | Lit les titres de la première ligne du tableau. get\_text(" ", strip=True) donne le texte propre de chaque cellule <th>. |
| 83 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if any(COLONNE_NOM in titre for titre in titres) and COLONNE_PUISSANCE in titres:</code> | Le bon tableau a une colonne qui contient « Centrale hydroélectrique » et une colonne « Puissance (MW) ». On le repère par ses titres, pas par sa position. |
| 84 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return tableau</code> | Retourne ce tableau. |
| 86 | <code>&nbsp;&nbsp;&nbsp;&nbsp;raise _erreur(&quot;Aucun tableau de centrales avec une colonne &#x27;Puissance (MW)&#x27; dans la page&quot;)</code> | Aucun tableau ne convient : erreur claire. La page a sans doute changé. |
| 89 | <code>def extraire_centrales(html):</code> | La fonction qui extrait les centrales du HTML. |
| 90 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;&quot;&quot;Extrait du HTML la liste des centrales, chacune sous forme d&#x27;objet Centrale.&quot;&quot;&quot;</code> | Docstring. |
| 91 | <code>&nbsp;&nbsp;&nbsp;&nbsp;soupe = BeautifulSoup(html, &quot;html.parser&quot;)</code> | Lit le HTML avec l'analyseur standard de Python. |
| 93 | <code>&nbsp;&nbsp;&nbsp;&nbsp;# Les notes de bas de page [2], [note 1]… gêneraient la lecture des textes</code> | Commentaire : les notes de bas de page. |
| 94 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for note in soupe.find_all(&quot;sup&quot;, class_=&quot;reference&quot;):</code> | Trouve toutes les balises <sup class="reference">, qui contiennent les [1], [2]… |
| 95 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;note.decompose()</code> | Les supprime du document. |
| 97 | <code>&nbsp;&nbsp;&nbsp;&nbsp;tableau = trouver_tableau_centrales(soupe)</code> | Trouve le tableau des centrales. |
| 98 | <code>&nbsp;&nbsp;&nbsp;&nbsp;lignes = tableau.find_all(&quot;tr&quot;)</code> | Récupère toutes ses lignes <tr>. |
| 100 | <code>&nbsp;&nbsp;&nbsp;&nbsp;titres = [th.get_text(&quot; &quot;, strip=True) for th in lignes[0].find_all(&quot;th&quot;)]</code> | Lit les titres de la première ligne. |
| 101 | <code>&nbsp;&nbsp;&nbsp;&nbsp;positions = {titres.index(titre): cle for titre, cle in COLONNES_UTILES.items() if titre in titres}</code> | Construit un dictionnaire position → clé. Par exemple, si « Puissance (MW) » est la 3e colonne, on obtient {2: "puissance\_mw"}. Les colonnes absentes sont ignorées. |
| 103 | <code>&nbsp;&nbsp;&nbsp;&nbsp;centrales = []</code> | La liste des centrales trouvées, vide au départ. |
| 104 | <code>&nbsp;&nbsp;&nbsp;&nbsp;ignorees = 0</code> | Le compteur de lignes ignorées. |
| 106 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for ligne in lignes[1:]:</code> | Parcourt les lignes, sauf la première (les titres). |
| 107 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;cellules = ligne.find_all(&quot;td&quot;)</code> | Récupère les cellules <td> de la ligne. |
| 109 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if len(cellules) != len(titres):</code> | Une ligne qui n'a pas le bon nombre de cellules (une ligne de total, une cellule fusionnée) n'est pas une centrale… |
| 110 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ignorees += 1</code> | …on la compte… |
| 111 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code> | …et on passe à la suivante. |
| 113 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;centrale = {cle: cellules[i].get_text(&quot; &quot;, strip=True) for i, cle in positions.items()}</code> | Construit un dictionnaire avec le texte de chaque colonne utile. |
| 114 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;centrale[&quot;puissance_mw&quot;] = nettoyer_nombre(centrale[&quot;puissance_mw&quot;])</code> | Convertit la puissance en nombre. |
| 116 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if centrale[&quot;puissance_mw&quot;] is None:</code> | Puissance illisible : |
| 117 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;ignorees += 1</code> | on compte la ligne… |
| 118 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;continue</code> | …et on passe à la suivante. |
| 120 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;centrales.append(Centrale(**centrale))</code> | Crée un objet Centrale à partir du dictionnaire. \*\*centrale transmet chaque clé comme argument nommé. |
| 122 | <code>&nbsp;&nbsp;&nbsp;&nbsp;log.info(&quot;%d centrales extraites, %d lignes ignorées&quot;, len(centrales), ignorees)</code> | Note le nombre de centrales extraites et de lignes ignorées. |
| 123 | <code>&nbsp;&nbsp;&nbsp;&nbsp;return centrales</code> | Retourne la liste des objets Centrale. |
| 126 | <code>if __name__ == &quot;__main__&quot;:</code> | Test manuel du module. |
| 127 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.affichage import mw</code> | mw formate un nombre en mégawatts (« 1 903 MW »). |
| 128 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.journal import configurer_journal</code> | Importe la préparation du journal. |
| 129 | <code>&nbsp;&nbsp;&nbsp;&nbsp;from src.modele import capacite_totale</code> | Importe la fonction qui additionne la puissance des centrales. |
| 131 | <code>&nbsp;&nbsp;&nbsp;&nbsp;configurer_journal()</code> | Prépare le journal. |
| 132 | <code>&nbsp;&nbsp;&nbsp;&nbsp;centrales = extraire_centrales(telecharger_page())</code> | Télécharge et extrait les centrales. |
| 134 | <code>&nbsp;&nbsp;&nbsp;&nbsp;print(f&quot;{len(centrales)} centrales, puissance totale : {mw(capacite_totale(centrales))}&quot;)</code> | Affiche le nombre de centrales et la puissance totale. |
| 136 | <code>&nbsp;&nbsp;&nbsp;&nbsp;print(&quot;Les 5 plus puissantes :&quot;)</code> | Titre du classement. |
| 137 | <code>&nbsp;&nbsp;&nbsp;&nbsp;for c in sorted(centrales, key=lambda c: c.puissance_mw, reverse=True)[:5]:</code> | Trie les centrales de la plus puissante à la moins puissante et garde les 5 premières. |
| 138 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;print(f&quot;  {c.nom:&lt;30} {mw(c.puissance_mw):&gt;10}&quot;)</code> | Affiche le nom aligné à gauche sur 30 caractères, et la puissance alignée à droite sur 10. |
