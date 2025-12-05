FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker.py .

# Le worker ne publie pas de port, il tourne en tâche de fond
CMD ["python", "worker.py"]
