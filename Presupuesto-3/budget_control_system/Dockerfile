# syntax=docker/dockerfile:1
# ---------- Etapa 1: dependencias ---------- #
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /install

# psycopg2 y otras dependencias nativas necesitan herramientas de compilación.
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --prefix=/install/deps -r requirements.txt


# ---------- Etapa 2: imagen final (ligera) ---------- #
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    BUDGET_PARAMETERS_FILE=/app/config/budget_parameters.yaml \
    ATTACHMENTS_DIR=/app/var/attachments

WORKDIR /app

# bash es necesario para el entrypoint; se instala mínimamente.
RUN apt-get update && apt-get install -y --no-install-recommends bash \
    && rm -rf /var/lib/apt/lists/*

# Copiamos solo las dependencias ya instaladas, no las herramientas de build.
COPY --from=builder /install/deps /usr/local
COPY src/ ./src/
COPY config/ ./config/
COPY scripts/ ./scripts/
# La carpeta data/ es opcional (la matriz puede montarse como volumen o cargarse
# por API). El comodín + creación previa evita que el build falle si no existe.
RUN mkdir -p ./data
COPY data* ./data/

# El entrypoint se genera aquí (inline) para no depender de copiar un archivo
# externo: así el build no puede fallar por "docker/entrypoint.sh: not found".
# El delimitador 'EOF' entre comillas evita la expansión de variables en build:
# las ${...} se resuelven en tiempo de ejecución, dentro del contenedor.
RUN cat > /app/entrypoint.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

echo "==> [1/3] Esperando base de datos..."
python scripts/wait_for_db.py

if [ "${AUTO_INGEST_MATRIX:-false}" = "true" ]; then
  echo "==> [2/3] AUTO_INGEST_MATRIX=true - buscando matrices en /app/data..."
  shopt -s nullglob
  found=0
  for f in /app/data/*.xlsx /app/data/*.xlsm; do
    echo "    - Ingiriendo $(basename "$f")"
    python scripts/ingest_matrix.py "$f" || echo "    (aviso: fallo la ingesta de $f, se continua)"
    found=1
  done
  [ "$found" = "0" ] && echo "    (no se encontraron matrices en /app/data)"
else
  echo "==> [2/3] AUTO_INGEST_MATRIX!=true - se omite la carga automatica."
fi

echo "==> [3/3] Arrancando API en http://0.0.0.0:8000 ..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
EOF

RUN chmod +x /app/entrypoint.sh

# Usuario sin privilegios: buena práctica de seguridad en contenedores.
RUN useradd --create-home --uid 1001 appuser \
    && mkdir -p /app/var/attachments \
    && chown -R appuser:appuser /app/var
USER appuser

EXPOSE 8000

# Healthcheck a nivel de contenedor.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0) if urllib.request.urlopen('http://localhost:8000/health').status==200 else sys.exit(1)"

# El entrypoint espera la DB, autocarga la matriz (si procede) y arranca la API.
ENTRYPOINT ["/app/entrypoint.sh"]
