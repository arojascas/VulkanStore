FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY . /usr/share/nginx/html
COPY config.docker.js /usr/share/nginx/html/js/config.js

EXPOSE 80
