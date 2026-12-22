FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker.py .

# Ne pas tourner en root
USER 10001

# Le worker ne publie pas de port, il tourne en tâche de fond
CMD ["python", "worker.py"]
