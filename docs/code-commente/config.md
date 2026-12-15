# `src/config.py` commenté ligne par ligne

[← Tous les fichiers](README.md) · 1. Entrée et collecte · 69 lignes · [le fichier dans le dépôt](../../src/config.py)

| Ligne | Code | Ce que fait la ligne |
|---:|---|---|
| 1 | <code>import os</code> | os permet de lire les variables d'environnement (POSTGRES\_PASSWORD, KAFKA\_SERVEURS…). |
| 2 | <code>from pathlib import Path</code> | Path, de pathlib, manipule les chemins de fichiers de la même façon sous Windows et sous Linux. |
| 4 | <code>from dotenv import load_dotenv</code> | load\_dotenv, de la bibliothèque python-dotenv, copie le contenu du fichier .env dans les variables d'environnement. |
| 6 | <code># Source 1 : demande d&#x27;électricité (Hydro-Québec, données ouvertes)</code> | Commentaire : la première source de données. |
| 7 | <code>URL_DEMANDE = &quot;https://www.hydroquebec.com/data/documents-donnees/donnees-ouvertes/json/demande.json&quot;</code> | L'adresse du JSON public d'Hydro-Québec qui donne la demande d'électricité aux 15 minutes. |
| 9 | <code># Temps maximal d&#x27;attente d&#x27;une réponse, en secondes</code> | Commentaire qui explique la constante suivante. |
| 10 | <code>TIMEOUT_SECONDES = 30</code> | Si un site ne répond pas en 30 secondes, la requête abandonne au lieu d'attendre pour toujours. |
| 12 | <code># Chemins du projet, calculés à partir de l&#x27;emplacement de ce fichier</code> | Commentaire : les chemins sont calculés, jamais écrits en dur. |
| 13 | <code>RACINE = Path(__file__).resolve().parent.parent</code> | \_\_file\_\_ est le chemin de config.py ; resolve() le rend absolu ; parent remonte à src/, et parent encore à la racine du projet. Le projet fonctionne donc où qu'il soit copié. |
| 14 | <code>DOSSIER_RAW = RACINE / &quot;data&quot; / &quot;raw&quot;</code> | Le dossier de la zone brute : les JSON tels que reçus. L'opérateur / de Path assemble les morceaux du chemin. |
| 15 | <code>DOSSIER_PROCESSED = RACINE / &quot;data&quot; / &quot;processed&quot;</code> | Le dossier des CSV consolidés. |
| 16 | <code>DOSSIER_LOGS = RACINE / &quot;logs&quot;</code> | Le dossier du journal pipeline.log. |
| 17 | <code>DOSSIER_CAPTURES = RACINE / &quot;docs&quot; / &quot;captures&quot;</code> | Le dossier où les graphiques sont redessinés. |
| 19–20 | <code># Paramètres des bases de données : lus dans le fichier .env (jamais versionné),<br># ou dans les variables d&#x27;environnement. Modèle à copier : .env.example</code> | Commentaire : les mots de passe ne sont jamais dans le code. Ils viennent du fichier .env, ignoré par Git, ou de l'environnement (Docker, Airflow). |
| 21 | <code>load_dotenv(RACINE / &quot;.env&quot;)</code> | Charge le fichier .env de la racine. S'il n'existe pas, rien ne se passe et les valeurs par défaut s'appliquent. |
| 23 | <code># Persistance SQL : PostgreSQL, lancé dans Docker (docker-compose.yml)</code> | Commentaire : la base SQL. |
| 24 | <code>POSTGRES = {</code> | Un dictionnaire qui regroupe les paramètres de connexion à PostgreSQL, dans le format attendu par psycopg. |
| 25 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;host&quot;: os.environ.get(&quot;POSTGRES_HOST&quot;, &quot;localhost&quot;),</code> | L'adresse du serveur. os.environ.get lit la variable, et prend « localhost » si elle n'existe pas. |
| 26 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;port&quot;: int(os.environ.get(&quot;POSTGRES_PORT&quot;, &quot;5432&quot;)),</code> | Le port. Les variables d'environnement sont toujours du texte : int() le convertit en nombre. |
| 27 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;dbname&quot;: os.environ.get(&quot;POSTGRES_DB&quot;, &quot;observatoire_hydro_quebec&quot;),</code> | Le nom de la base de données. |
| 28 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;user&quot;: os.environ.get(&quot;POSTGRES_USER&quot;, &quot;observatoire&quot;),</code> | L'utilisateur PostgreSQL. |
| 29 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;password&quot;: os.environ.get(&quot;POSTGRES_PASSWORD&quot;),</code> | Le mot de passe, sans valeur par défaut : s'il manque, il vaut None, et le pipeline saute l'écriture SQL au lieu de planter. |
| 30 | <code>}</code> | Ferme le dictionnaire. |
| 32 | <code># Persistance NoSQL : MongoDB, lancé dans Docker (docker-compose.yml)</code> | Commentaire : la base NoSQL. |
| 33 | <code>MONGODB_URI = os.environ.get(&quot;MONGODB_URI&quot;)</code> | L'adresse complète de MongoDB (utilisateur, mot de passe, serveur). None si elle n'est pas définie. |
| 34 | <code>MONGODB_BASE = os.environ.get(&quot;MONGODB_BASE&quot;, &quot;observatoire_hydro_quebec&quot;)</code> | Le nom de la base MongoDB. |
| 36 | <code># Collecte en flux : Kafka, lancé dans Docker (docker-compose.yml)</code> | Commentaire : Kafka. |
| 37 | <code>KAFKA_SERVEURS = os.environ.get(&quot;KAFKA_SERVEURS&quot;)</code> | L'adresse du courtier Kafka (localhost:9092 sous Windows, kafka:29092 entre conteneurs). None désactive Kafka. |
| 38 | <code>SUJET_DEMANDE = &quot;hydro-quebec.demande&quot;</code> | Le nom du sujet (topic) où sont publiées les mesures de demande. |
| 39 | <code>GROUPE_CONSOMMATEUR = &quot;observatoire-hydro-quebec&quot;</code> | Le nom du groupe de consommateurs : Kafka retient où ce groupe s'est arrêté de lire (l'offset). |
| 41–42 | <code># ETL sur AWS (Learner Lab) : S3 en entrée, crawler Glue, Athena, S3 en sortie.<br># Les identifiants AWS ne sont jamais ici : boto3 les lit dans le profil de l&#x27;utilisateur (~/.aws).</code> | Commentaire : les paramètres AWS. Les identifiants secrets ne sont jamais ici ; boto3 les lit lui-même dans ~/.aws/credentials. |
| 43 | <code>AWS_REGION = os.environ.get(&quot;AWS_REGION&quot;, &quot;us-east-1&quot;)</code> | La région AWS du Learner Lab. |
| 44 | <code>S3_ENTREE = os.environ.get(&quot;S3_ENTREE&quot;, &quot;observatoire-hydro-quebec-input&quot;)</code> | Le bucket S3 d'entrée. Dans le .env, il vaut data-science-bucket--2ac21580, le bucket fourni par le lab. |
| 45 | <code>S3_SORTIE = os.environ.get(&quot;S3_SORTIE&quot;, &quot;observatoire-hydro-quebec-output&quot;)</code> | Le bucket S3 de sortie (glue-1950-bucket--2ac21580 dans le .env). |
| 46 | <code>GLUE_BASE = &quot;observatoire_hydro_quebec&quot;</code> | Le nom de la base du catalogue Glue. |
| 47 | <code>GLUE_ROBOT = &quot;observatoire-hydro-quebec-crawler&quot;</code> | Le nom du crawler Glue qui lit le CSV et crée la table. |
| 48 | <code>GLUE_ROLE = os.environ.get(&quot;GLUE_ROLE&quot;, &quot;LabRole&quot;)  # rôle IAM fourni par le Learner Lab</code> | Le rôle IAM que Glue utilise pour lire S3. Le Learner Lab du cours demande gluelab, réglé dans le .env. |
| 50 | <code># Source 3 : météo horaire de Montréal (Open-Meteo, licence CC BY 4.0)</code> | Commentaire : la source météo et sa licence. |
| 51 | <code>URL_METEO = &quot;https://api.open-meteo.com/v1/forecast&quot;</code> | L'adresse de l'API Open-Meteo. |
| 52 | <code>PARAMS_METEO = {</code> | Les paramètres envoyés à l'API, dans un dictionnaire. requests les ajoutera à l'adresse (?latitude=…&longitude=…). |
| 53 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;latitude&quot;: 45.50,</code> | Latitude de Montréal. |
| 54 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;longitude&quot;: -73.57,</code> | Longitude de Montréal. |
| 55 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;hourly&quot;: &quot;temperature_2m&quot;,</code> | On ne demande qu'une variable : la température à 2 mètres du sol, heure par heure. |
| 56 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;past_days&quot;: 7,</code> | Les 7 jours passés… |
| 57 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;forecast_days&quot;: 1,</code> | …et 1 jour de prévision. |
| 58 | <code>&nbsp;&nbsp;&nbsp;&nbsp;&quot;timezone&quot;: &quot;America/Toronto&quot;,</code> | Indispensable : les heures sont rendues à l'heure du Québec. Sans ce paramètre, elles seraient en UTC, décalées de 5 heures par rapport à la demande. |
| 59 | <code>}</code> | Ferme le dictionnaire. |
| 61 | <code># Source 2 : centrales hydroélectriques du Québec (Wikipédia, licence CC BY-SA)</code> | Commentaire : la source scrapée et sa licence. |
| 62 | <code>URL_CENTRALES = &quot;https://fr.wikipedia.org/wiki/Liste_des_centrales_hydro%C3%A9lectriques_au_Qu%C3%A9bec&quot;</code> | L'adresse de la page Wikipédia des centrales. Les accents y sont encodés (%C3%A9 = é). |
| 64 | <code># Identité envoyée aux sites web : un collecteur honnête dit qui il est</code> | Commentaire : pourquoi le robot s'identifie. |
| 65 | <code>USER_AGENT = &quot;observatoire-hydro-quebec/1.0 (projet etudiant; courriel de contact)&quot;</code> | Le User-Agent envoyé à Wikipédia : le nom du projet et un moyen de contact (masqué sur cette page). |
| 67–68 | <code># Contrôle de qualité : variation maximale jugée normale entre deux mesures de 15 minutes.<br># Variations normales observées : jusqu&#x27;à 784 MW. Anomalie du 11/12 à 10 h 45 : -4 547 MW.</code> | Commentaire : d'où vient le seuil. Les variations normales observées vont jusqu'à 784 MW ; l'anomalie du 11 décembre fait -4 547 MW. |
| 69 | <code>SEUIL_VARIATION_MW = 2000</code> | Au-delà de 2 000 MW entre deux mesures de 15 minutes, la variation est signalée comme anomalie. |
