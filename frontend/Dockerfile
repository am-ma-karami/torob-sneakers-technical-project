FROM node:22-alpine AS build
WORKDIR /app
ARG VITE_PUBLIC_DEMO=true
ENV VITE_PUBLIC_DEMO=$VITE_PUBLIC_DEMO
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build
FROM nginxinc/nginx-unprivileged:stable-alpine
USER root
RUN mkdir -p /etc/nginx/templates && chown -R 101:0 /etc/nginx/conf.d /etc/nginx/templates
COPY --chown=101:0 frontend/nginx.conf /etc/nginx/templates/default.conf.template
COPY frontend/security-headers.conf /etc/nginx/security-headers.conf
USER 101
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
