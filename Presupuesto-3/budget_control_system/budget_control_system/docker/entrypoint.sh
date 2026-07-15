#!/usr/bin/env bash
# Entrypoint del contenedor. Orquesta el arranque en 3 pasos:
#   1. Espera a que la base de datos acepte conexiones.
#   2. (Opcional) Ingiere automáticamente las matrices .xlsx de /app/data.
#   3. Arranca la API (uvicorn), que además crea el esquema y el scheduler.
set -euo pipefail

echo "==> [1/3] Esperando base de datos..."
python scripts/wait_for_db.py

if [ "${AUTO_INGEST_MATRIX:-false}" = "true" ]; then
  echo "==> [2/3] AUTO_INGEST_MATRIX=true — buscando matrices en /app/data..."
  shopt -s nullglob
  found=0
  for f in /app/data/*.xlsx /app/data/*.xlsm; do
    echo "    - Ingiriendo $(basename "$f")"
    python scripts/ingest_matrix.py "$f" || echo "    (aviso: falló la ingesta de $f, se continúa)"
    found=1
  done
  [ "$found" = "0" ] && echo "    (no se encontraron matrices en /app/data)"
else
  echo "==> [2/3] AUTO_INGEST_MATRIX!=true — se omite la carga automática."
fi

echo "==> [3/3] Arrancando API en http://0.0.0.0:8000 ..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
