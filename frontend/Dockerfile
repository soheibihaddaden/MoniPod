# Variante de Nginx prévue pour tourner sans root (port 8080)
FROM docker.io/nginxinc/nginx-unprivileged:stable-alpine

# Copier la config Nginx
COPY nginx.conf /etc/nginx/nginx.conf

# Copier les pages HTML
COPY index.html /usr/share/nginx/html/index.html

# Utilisateur "nginx" de l'image
USER 101

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
