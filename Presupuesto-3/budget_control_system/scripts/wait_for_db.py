"""Espera a que la base de datos esté disponible antes de arrancar la API.

Complementa el `depends_on: condition: service_healthy` de docker-compose con una
comprobación real de conexión desde la aplicación (útil también fuera de compose).
Con SQLite no hay nada que esperar y termina de inmediato.
"""
from __future__ import annotations

import sys
import time

from sqlalchemy import create_engine, text

from app.core.config import get_settings


def wait(max_attempts: int = 30, delay_seconds: float = 2.0) -> None:
    url = get_settings().database_url
    if url.startswith("sqlite"):
        print("wait_for_db: SQLite, no requiere espera.")
        return

    engine = create_engine(url, pool_pre_ping=True)
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"wait_for_db: base de datos disponible (intento {attempt}).")
            return
        except Exception as exc:  # noqa: BLE001
            print(f"wait_for_db: intento {attempt}/{max_attempts} falló ({exc.__class__.__name__}); "
                  f"reintento en {delay_seconds}s...")
            time.sleep(delay_seconds)

    print("wait_for_db: la base de datos no respondió a tiempo.", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    wait()
