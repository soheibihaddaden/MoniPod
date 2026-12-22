FROM python:3.12-slim

WORKDIR /app

# Copier les dépendances
COPY requirements.txt .

# Installer les deps
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code de l'app
COPY app ./app

# Ne pas tourner en root
USER 10001

EXPOSE 8002

# Lancer Flask via notre main.py
CMD ["python", "app/main.py"]
