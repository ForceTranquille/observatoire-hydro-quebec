# Image du pipeline. Les identifiants ne sont jamais copiés dans l'image :
# ils arrivent au lancement, par docker compose et le fichier .env.
FROM python:3.11-slim

WORKDIR /app

# L'heure du Québec : sans elle, le conteneur vit en UTC et date les fichiers bruts avec 5 heures d'avance
ENV TZ=America/Toronto
RUN apt-get update \
    && apt-get install --yes --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# Les dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mod_main.py .
COPY src/ src/

CMD ["python", "mod_main.py"]
