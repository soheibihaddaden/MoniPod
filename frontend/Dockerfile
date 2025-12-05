FROM docker.io/library/nginx:alpine

# Copier la config Nginx
COPY nginx.conf /etc/nginx/nginx.conf

# Copier les pages HTML
COPY index.html /usr/share/nginx/html/index.html


EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
