# Monipod

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.x-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Nginx](https://img.shields.io/badge/Nginx-1.x-009639?logo=nginx&logoColor=white)](https://nginx.org/)
[![Container](https://img.shields.io/badge/Podman%20%2F%20Docker-ready-772953?logo=podman&logoColor=white)](https://podman.io/)

Monipod est un mini outil de supervision d’uptime pour sites web / API. Il enregistre les checks en base, expose un tableau de bord web et permet d’ajouter / supprimer des services à surveiller.

![Interface Monipod](frontend/screenshot.png)

## Architecture rapide

- **frontend** : page HTML servie par Nginx (`frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/index.html`).
- **backend** : API Flask + PostgreSQL pour stocker services et résultats (`backend/app/main.py`).
- **worker** : script Python qui exécute périodiquement les checks HTTP et insère les résultats en base (`worker/worker.py`).
- **docker-compose** (ou podman-compose) orchestre les conteneurs.

## Fonctionnalités clés

- Ajouter / supprimer des services à surveiller.
- Check périodique via le worker (intervalle configurable, défaut 30s).
- Statuts, latences, horodatage du dernier check, tri/filtre et suppression depuis le tableau.
- Bouton “Rafraîchir” qui force un check immédiat côté backend avant d’actualiser la liste.

## Démarrage rapide

### Avec podman-compose (par défaut dans ce repo)
```bash
podman-compose up -d
```

### Avec docker-compose
```bash
docker-compose up -d
```

Ensuite ouvrez `http://localhost:8090/index.html`.

## Variables d’environnement utiles

- `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` : config PostgreSQL (backend + worker).
- `CHECK_INTERVAL_SECONDS` : fréquence de check pour le worker (défaut 30).

## API principale (prefix `/api`)

- `GET /api/status` : liste des services avec dernier check.
- `POST /api/status/refresh` : lance un check immédiat de tous les services actifs.
- `GET /api/services` : liste des services.
- `POST /api/services` : ajoute un service `{ name, url, is_active }`.
- `DELETE /api/services/:id` : supprime un service (et son historique).

## Développement local

```bash
# Backend
cd backend
pip install -r requirements.txt
python app/main.py

# Worker
cd worker
pip install -r requirements.txt
python worker.py
```

Lancez PostgreSQL en local ou via `docker-compose`/`podman-compose` pour que backend/worker puissent se connecter.

## Structure du projet

- `backend/` : API Flask + modèle de données minimal.
- `frontend/` : assets statiques et conf Nginx.
- `worker/` : checker périodique.
- `docker-compose.yaml` : orchestration des services (db, backend, worker, frontend).
- `architecture.pdf` : schéma haut niveau (si présent).

## Notes

- Le bouton **Rafraîchir** de l’interface déclenche `/api/status/refresh` avant de recharger les statuts.
- Les statuts “UP/DOWN” sont enregistrés en base dans la table `checks` et visibles via l’API ou le tableau HTML.
