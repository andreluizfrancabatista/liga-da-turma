FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --system --uid 10001 --no-create-home liga

# Usado só pelo docker-compose.dev.yml: acrescenta as ferramentas de teste
FROM base AS desenvolvimento
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

FROM base AS producao
COPY alembic.ini .
COPY migracoes ./migracoes
COPY app ./app
USER liga
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/liga-da-turma/api/v1/saude', timeout=4)"
# As migrações rodam uma vez, antes de a API começar a responder. O log de acesso fica só no Nginx do host.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${API_PROCESSOS:-2} --no-access-log --no-server-header"]
