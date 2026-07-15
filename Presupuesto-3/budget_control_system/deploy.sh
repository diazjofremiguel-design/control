#!/usr/bin/env bash
# Despliegue rápido del Sistema de Control Presupuestario.
#   ./deploy.sh          -> construye y levanta API + PostgreSQL en segundo plano
#   ./deploy.sh logs     -> sigue los logs de la API
#   ./deploy.sh down     -> detiene y elimina los contenedores
#   ./deploy.sh reset    -> detiene y BORRA también el volumen de datos
set -euo pipefail

# Elige 'docker compose' (v2) o 'docker-compose' (v1) según lo disponible.
if docker compose version >/dev/null 2>&1; then
  DC="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  echo "ERROR: se requiere Docker con Compose. Instala Docker Desktop o el plugin compose." >&2
  exit 1
fi

cmd="${1:-up}"
case "$cmd" in
  up)
    [ -f .env ] || { cp .env.example .env; echo "Creado .env desde .env.example"; }
    echo "Construyendo y levantando el stack..."
    $DC up --build -d
    PORT="${API_PORT:-8000}"
    echo
    echo "Listo. Servicios:"
    echo "  API      -> http://localhost:${PORT}"
    echo "  Swagger  -> http://localhost:${PORT}/docs"
    echo "  Health   -> http://localhost:${PORT}/health"
    echo
    echo "Ver logs:  ./deploy.sh logs      Detener:  ./deploy.sh down"
    echo "Puerto ocupado? Usa otro:  API_PORT=8080 ./deploy.sh"
    ;;
  logs)  $DC logs -f api ;;
  down)  $DC down ;;
  reset) $DC down -v ;;
  *) echo "Uso: ./deploy.sh [up|logs|down|reset]"; exit 1 ;;
esac
