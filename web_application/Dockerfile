# Web Application: the built single-page app, served by nginx, which also passes /api to Core Service.
#
# Build from the repository root (the app imports domain-enum-labels):
#   docker build -f web_application/Dockerfile .
# NGINX_SITE_CONFIG picks HTTPS (staging, the default) or HTTP (local development).
FROM node:22-alpine AS build

WORKDIR /app
COPY domain-enum-labels domain-enum-labels
COPY web_application/package.json web_application/package-lock.json web_application/
RUN cd web_application && npm ci
COPY web_application web_application
RUN cd web_application && npm run build


FROM nginx:1.27-alpine

ARG NGINX_SITE_CONFIG=nginx_site_and_api_proxy_https.conf
COPY web_application/${NGINX_SITE_CONFIG} /etc/nginx/conf.d/default.conf
COPY --from=build /app/web_application/dist /usr/share/nginx/html

EXPOSE 80 443
