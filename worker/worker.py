import os
import time
import requests
import psycopg2
from psycopg2.extras import RealDictCursor

DB_HOST = os.getenv("DB_HOST", "podstatus-db")
DB_NAME = os.getenv("DB_NAME", "podstatus_db")
DB_USER = os.getenv("DB_USER", "podstatus")
DB_PASSWORD = os.getenv("DB_PASSWORD", "podstatuspass")

CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "30"))  # toutes les 30s par défaut


def get_db_connection():
    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    return conn


def fetch_active_services():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id, name, url FROM services WHERE is_active = TRUE ORDER BY id;")
    services = cur.fetchall()
    cur.close()
    conn.close()
    return services


def record_check(service_id, status, latency_ms):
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


def check_service(service):
    service_id = service["id"]
    url = service["url"]

    status = "DOWN"
    latency_ms = None

    start = time.monotonic()
    try:
        resp = requests.get(url, timeout=5)
        latency_ms = int((time.monotonic() - start) * 1000)
        if resp.status_code < 500:
            status = "UP"
    except Exception as e:
        print(f"[worker] Erreur en checkant {url}: {e}", flush=True)

    print(f"[worker] Service {service_id} ({url}) -> {status} ({latency_ms}ms)", flush=True)
    record_check(service_id, status, latency_ms)


def run_loop():
    print("[worker] PodStatus worker démarré.", flush=True)
    print(f"[worker] Intervalle de check: {CHECK_INTERVAL_SECONDS}s", flush=True)

    while True:
        try:
            services = fetch_active_services()
            if not services:
                print("[worker] Aucun service actif à checker.", flush=True)
            for svc in services:
                check_service(svc)
        except Exception as e:
            print(f"[worker] Erreur générale: {e}", flush=True)

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    run_loop()
