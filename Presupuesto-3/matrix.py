"""Endpoints del módulo de conexión con la matriz de presupuesto.

Expone la API JSON (adjuntar, listar, previsualizar, sincronizar, desconectar)
y sirve una interfaz web ligera para adjuntar por arrastrar y soltar.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.dtos import (
    AccountBreakdownOut,
    ImportResultOut,
    MatrixAttachmentOut,
    MatrixPreviewOut,
)
from app.services.matrix_connection import MatrixConnectionService
from app.web.matrix_console import MATRIX_CONSOLE_HTML

router = APIRouter()


@router.post("/matrix/attach", response_model=MatrixAttachmentOut, tags=["Conexión de matriz"])
async def attach_matrix(
    file: UploadFile = File(..., description="Matriz de presupuesto (.xlsx)"),
    auto_sync: bool = Query(default=False, description="Sincronizar al sistema tras validar"),
    db: Session = Depends(get_db),
):
    """Adjunta y conecta una matriz Excel: la almacena, valida y registra su estado."""
    if not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Se espera un archivo .xlsx/.xlsm")
    content = await file.read()
    attachment = MatrixConnectionService(db).attach(
        filename=file.filename, content=content, auto_sync=auto_sync
    )
    return attachment


@router.get("/matrix", response_model=list[MatrixAttachmentOut], tags=["Conexión de matriz"])
def list_matrices(db: Session = Depends(get_db)):
    """Lista las matrices conectadas y su estado."""
    return MatrixConnectionService(db).list_attachments()


@router.get("/matrix/{attachment_id}", response_model=MatrixAttachmentOut, tags=["Conexión de matriz"])
def get_matrix(attachment_id: int, db: Session = Depends(get_db)):
    try:
        return MatrixConnectionService(db).get(attachment_id)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))


@router.get("/matrix/{attachment_id}/preview", response_model=MatrixPreviewOut, tags=["Conexión de matriz"])
def preview_matrix(attachment_id: int, db: Session = Depends(get_db)):
    """Previsualiza el contenido (resumen por cuenta) sin impactar los datos del sistema."""
    try:
        p = MatrixConnectionService(db).preview(attachment_id)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return MatrixPreviewOut(
        fiscal_year=p.fiscal_year,
        periods=p.periods,
        item_count=p.item_count,
        total_annual=p.total_annual,
        by_account=[AccountBreakdownOut(**vars(b)) for b in p.by_account],
    )


@router.post("/matrix/{attachment_id}/sync", response_model=ImportResultOut, tags=["Conexión de matriz"])
def sync_matrix(attachment_id: int, db: Session = Depends(get_db)):
    """Sincroniza la matriz conectada: vuelca sus ítems a líneas presupuestarias."""
    try:
        result = MatrixConnectionService(db).sync(attachment_id)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return ImportResultOut(**vars(result))


@router.delete("/matrix/{attachment_id}", status_code=204, tags=["Conexión de matriz"])
def detach_matrix(attachment_id: int, db: Session = Depends(get_db)):
    """Desconecta la matriz: elimina el registro y el archivo almacenado."""
    try:
        MatrixConnectionService(db).detach(attachment_id)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return None


@router.get("/matrix-console", response_class=HTMLResponse, include_in_schema=False)
def matrix_console():
    """Interfaz web para adjuntar y conectar matrices de presupuesto."""
    return HTMLResponse(content=MATRIX_CONSOLE_HTML)
