"""Tests del módulo de conexión de matriz (adjuntar, previsualizar, sincronizar)."""
import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domain.enums import MatrixStatus
from app.services.matrix_connection import MatrixConnectionService

MATRIX = Path("data/Control_Ppto_TI_Operaciones_2026.xlsx")


@pytest.fixture()
def db(tmp_path, monkeypatch):
    # Base de datos y almacén de adjuntos aislados por test.
    monkeypatch.setenv("ATTACHMENTS_DIR", str(tmp_path / "attachments"))
    from app.core.config import get_settings
    get_settings.cache_clear()

    engine = create_engine(f"sqlite:///{tmp_path/'test.db'}", future=True)
    import app.domain.models  # noqa: F401  registra las tablas
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, future=True)
    session = Session()
    yield session
    session.close()
    get_settings.cache_clear()


@pytest.mark.skipif(not MATRIX.exists(), reason="matriz de ejemplo no presente")
def test_adjuntar_valida_la_matriz(db):
    svc = MatrixConnectionService(db)
    att = svc.attach(filename="matriz.xlsx", content=MATRIX.read_bytes(), auto_sync=False)
    assert att.status is MatrixStatus.VALIDATED
    assert att.item_count == 49
    assert att.total_annual == 695018337
    assert len(att.content_sha256) == 64


@pytest.mark.skipif(not MATRIX.exists(), reason="matriz de ejemplo no presente")
def test_previsualizar_desglosa_por_cuenta(db):
    svc = MatrixConnectionService(db)
    att = svc.attach(filename="matriz.xlsx", content=MATRIX.read_bytes())
    preview = svc.preview(att.id)
    assert preview.item_count == 49
    assert preview.periods == 12
    nombres = {b.account_name for b in preview.by_account}
    assert "Servicios externos críticos operacional" in nombres


@pytest.mark.skipif(not MATRIX.exists(), reason="matriz de ejemplo no presente")
def test_sincronizar_carga_lineas(db):
    svc = MatrixConnectionService(db)
    att = svc.attach(filename="matriz.xlsx", content=MATRIX.read_bytes())
    result = svc.sync(att.id)
    assert result.items_imported == 49
    assert result.budget_lines_upserted == 588   # 49 ítems x 12 meses
    refreshed = svc.get(att.id)
    assert refreshed.status is MatrixStatus.SYNCED
    assert refreshed.last_synced_at is not None


def test_adjuntar_archivo_invalido_marca_error(db):
    svc = MatrixConnectionService(db)
    att = svc.attach(filename="roto.xlsx", content=b"no soy un excel", auto_sync=False)
    assert att.status is MatrixStatus.ERROR
    assert "no se pudo validar" in att.message.lower()


@pytest.mark.skipif(not MATRIX.exists(), reason="matriz de ejemplo no presente")
def test_desconectar_elimina_registro(db):
    svc = MatrixConnectionService(db)
    att = svc.attach(filename="matriz.xlsx", content=MATRIX.read_bytes())
    stored = Path(att.stored_path)
    assert stored.exists()
    svc.detach(att.id)
    assert svc.list_attachments() == []
    assert not stored.exists()
