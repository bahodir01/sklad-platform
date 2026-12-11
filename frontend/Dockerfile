# Фронтенд (React + Vite) для prod: сборка в node, раздача статики nginx'ом.
# nginx же проксирует /api → api:8000 — один origin, без CORS (архитектура §2).
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
