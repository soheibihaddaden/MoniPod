import os
import time
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

# Config DB: on lit les variables d'environnement
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "podstatus_db")
DB_USER = os.getenv("DB_USER", "podstatus")
DB_PASSWORD = os.getenv("DB_PASSWORD", "podstatuspass")


def get_db_connection():
    """Retourne une nouvelle connexion à la base PostgreSQL."""
    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    return conn


def init_db():
    """Crée les tables nécessaires si elles n'existent pas."""
    conn = get_db_connection()
    cur = conn.cursor()

    # Table des services à monitorer
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS services (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT TRUE
        );
        """
    )

    # Table des checks (historique)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS checks (
            id SERIAL PRIMARY KEY,
            service_id INTEGER NOT NULL REFERENCES services(id) ON DELETE CASCADE,
            status TEXT NOT NULL,
            latency_ms INTEGER,
            checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )

    conn.commit()
    cur.close()
    conn.close()


def wait_for_db(retries=30, delay=2):
    """Attend que PostgreSQL accepte les connexions (il démarre après l'API au premier lancement)."""
    for attempt in range(1, retries + 1):
        try:
            get_db_connection().close()
            return
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            print(f"[backend] Base pas encore prête ({attempt}/{retries})", flush=True)
            time.sleep(delay)


def is_http_url(url):
    """Vérifie que l'URL est complète (http:// ou https:// + nom d'hôte)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.hostname)


def fetch_active_services():
    """Retourne la liste des services actifs à checker."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id, name, url FROM services WHERE is_active = TRUE ORDER BY id;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def record_check(service_id, status, latency_ms):
    """Enregistre un résultat de check pour un service."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO checks (service_id, status, latency_ms)
        VALUES (%s, %s, %s);
        """,
        (service_id, status, latency_ms),
    )
    conn.commit()
    cur.close()
    conn.close()


def run_check_for_service(service):
    """Effectue un check simple d'un service et persiste le résultat."""
    status = "DOWN"
    latency_ms = None
    start = time.monotonic()
    try:
        resp = requests.get(service["url"], timeout=5)
        latency_ms = int((time.monotonic() - start) * 1000)
        if resp.status_code < 500:
            status = "UP"
    except Exception as e:
        print(f"[backend] Erreur en checkant {service['url']}: {e}", flush=True)

    record_check(service["id"], status, latency_ms)
    return status, latency_ms


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "ok",
        "service": "podstatus-backend",
        "framework": "flask"
    })

@app.route("/services", methods=["POST"])
def create_service():
    """
    Crée un nouveau service à monitorer.
    JSON attendu : { "name": "...", "url": "...", "is_active": true }
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "a JSON object is required"}), 400

    name = data.get("name")
    url = data.get("url")
    is_active = data.get("is_active", True)

    if not name or not url:
        return jsonify({"error": "name and url are required"}), 400
    if not isinstance(name, str) or not isinstance(url, str) or not isinstance(is_active, bool):
        return jsonify({"error": "name and url must be strings, is_active a boolean"}), 400
    if not is_http_url(url):
        return jsonify({"error": "url must start with http:// or https://"}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO services (name, url, is_active)
        VALUES (%s, %s, %s)
        RETURNING id, name, url, is_active;
        """,
        (name, url, is_active),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        "message": "service created",
        "service": {
            "id": row[0],
            "name": row[1],
            "url": row[2],
            "is_active": row[3],
        },
    }), 201

@app.route("/services", methods=["GET"])
def list_services():
    """Renvoie la liste des services à monitorer."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id, name, url, is_active FROM services ORDER BY id;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)

@app.route("/services/<int:service_id>", methods=["DELETE"])
def delete_service(service_id):
    """Supprime un service et son historique."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM services WHERE id = %s RETURNING id;", (service_id,))
    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    if not deleted:
        return jsonify({"error": "service not found"}), 404

    return jsonify({"message": "service deleted", "id": deleted[0]})



@app.route("/status/refresh", methods=["POST"])
def status_refresh():
    """
    Déclenche un check immédiat de tous les services actifs et renvoie combien ont été traités.
    """
    services = fetch_active_services()
    checked = 0
    for svc in services:
        run_check_for_service(svc)
        checked += 1

    return jsonify({
        "message": "checks completed",
        "checked": checked
    })


@app.route("/status", methods=["GET"])
def status_all():
    """
    Renvoie pour chaque service son dernier statut connu.
    """
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # On prend le dernier check pour chaque service
    cur.execute(
        """
        SELECT
            s.id,
            s.name,
            s.url,
            s.is_active,
            c.status,
            c.latency_ms,
            c.checked_at
        FROM services s
        LEFT JOIN LATERAL (
            SELECT status, latency_ms, checked_at
            FROM checks c
            WHERE c.service_id = s.id
            ORDER BY checked_at DESC
            LIMIT 1
        ) c ON TRUE
        ORDER BY s.id;
        """
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)

@app.route("/services/<int:service_id>/checks", methods=["GET"])
def service_checks(service_id):
    """
    Renvoie l'historique des checks pour un service.
    Paramètre optionnel : ?limit=50
    """
    limit = request.args.get("limit", default=50, type=int)
    limit = max(1, min(limit, 500))

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        """
        SELECT id, status, latency_ms, checked_at
        FROM checks
        WHERE service_id = %s
        ORDER BY checked_at DESC
        LIMIT %s;
        """,
        (service_id, limit),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)


if __name__ == "__main__":
    # On initialise la DB au démarrage du conteneur
    wait_for_db()
    init_db()
    app.run(host="0.0.0.0", port=8002)
