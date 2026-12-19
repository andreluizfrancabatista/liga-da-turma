# O contexto é a raiz do projeto, porque o container web também serve a biblioteca do Colab.
FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/vite.config.js ./
COPY frontend/src ./src
COPY frontend/public ./public
RUN npm run build

FROM python:3.13-slim AS cliente
COPY cliente /cliente
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /pacote /cliente \
  && cd /pacote && for f in *.whl; do echo "<a href=\"$f\">$f</a>"; done > index.html

FROM nginx:1.28-alpine
COPY frontend/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY frontend/nginx/cabecalhos.conf /etc/nginx/cabecalhos.conf
COPY --from=build /app/dist /usr/share/nginx/html/liga-da-turma
COPY --from=cliente /pacote /usr/share/nginx/html/liga-da-turma/cliente
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/liga-da-turma/ || exit 1
