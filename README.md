# Monipod

Petit outil de monitoring d'uptime de services (sites web / API), basé sur :

- Backend : Flask + PostgreSQL
- Worker : script Python qui fait les checks régulièrement
- Frontend : Nginx servant une page HTML
- Conteneurs : Podman + podman-compose

## Lancement

```bash
podman-compose up -d
