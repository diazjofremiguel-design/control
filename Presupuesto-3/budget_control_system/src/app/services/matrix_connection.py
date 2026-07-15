"""Módulo de conexión con la matriz de presupuesto Excel.

Gestiona el ciclo de vida de la "conexión" con un archivo de matriz:

    adjuntar  -> almacena el archivo, calcula su hash, lo valida y registra
    previsualizar -> parsea sin persistir y devuelve un resumen por cuenta
    sincronizar -> vuelca la matriz a líneas presupuestarias del sistema
    listar / obtener -> consulta el estado de las matrices conectadas
    desconectar -> elimina el registro y el archivo almacenado

El archivo se guarda en un directorio escribible (configurable) para poder
re-sincronizar más tarde sin volver a subirlo.
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.parameters import BudgetParameters, get_parameters
from app.domain.enums import MatrixStatus
from app.domain.models import MatrixAttachment
from app.ingest.excel_loader import ExcelBudgetLoader, ParsedMatrix
from app.ingest.import_service import BudgetImportService, ImportResult


@dataclass
class AccountBreakdown:
    account_name: str
    item_count: int
    total_annual: Decimal


@dataclass
class MatrixPreview:
    fiscal_year: int
    periods: int
    item_count: int
    total_annual: Decimal
    by_account: list[AccountBreakdown]


class MatrixConnectionService:
    def __init__(self, db: Session, params: BudgetParameters | None = None) -> None:
        self.db = db
        self.params = params or get_parameters()
        self.storage_dir = Path(get_settings().attachments_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.loader = ExcelBudgetLoader(self.params)

    # --------------------------- Adjuntar ------------------------------ #
    def attach(self, *, filename: str, content: bytes, auto_sync: bool = False) -> MatrixAttachment:
        sha = hashlib.sha256(content).hexdigest()
        stored_path = self.storage_dir / f"{sha}.xlsx"
        stored_path.write_bytes(content)

        attachment = MatrixAttachment(
            filename=filename,
            content_sha256=sha,
            size_bytes=len(content),
            stored_path=str(stored_path),
            status=MatrixStatus.ATTACHED,
        )

        # Validación por parseo: si falla, se registra el error pero se conserva
        # el archivo para diagnóstico.
        try:
            matrix = self.loader.parse(str(stored_path))
            attachment.item_count = len(matrix.items)
            attachment.total_annual = matrix.total_annual
            attachment.fiscal_year = self.params.organization.fiscal_year
            attachment.status = MatrixStatus.VALIDATED
            attachment.message = "Matriz validada correctamente."
        except Exception as exc:  # noqa: BLE001
            attachment.status = MatrixStatus.ERROR
            attachment.message = f"No se pudo validar la matriz: {exc}"
            self.db.add(attachment)
            self.db.commit()
            self.db.refresh(attachment)
            return attachment

        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)

        if auto_sync:
            self.sync(attachment.id)
            self.db.refresh(attachment)
        return attachment

    # --------------------------- Previsualizar ------------------------- #
    def preview(self, attachment_id: int) -> MatrixPreview:
        attachment = self._get_or_raise(attachment_id)
        matrix = self.loader.parse(attachment.stored_path)
        return self._summarize(matrix)

    # --------------------------- Sincronizar --------------------------- #
    def sync(self, attachment_id: int) -> ImportResult:
        attachment = self._get_or_raise(attachment_id)
        matrix = self.loader.parse(attachment.stored_path)
        result = BudgetImportService(self.db, self.params).import_matrix(matrix)

        attachment.status = MatrixStatus.SYNCED
        attachment.last_synced_at = datetime.now(timezone.utc)
        attachment.item_count = result.items_imported
        attachment.total_annual = Decimal(result.total_annual)
        attachment.message = (
            f"Sincronizada: {result.items_imported} ítems, "
            f"{result.budget_lines_upserted} líneas."
        )
        self.db.commit()
        return result

    # --------------------------- Consulta ------------------------------ #
    def list_attachments(self) -> list[MatrixAttachment]:
        stmt = select(MatrixAttachment).order_by(MatrixAttachment.uploaded_at.desc())
        return list(self.db.scalars(stmt).all())

    def get(self, attachment_id: int) -> MatrixAttachment:
        return self._get_or_raise(attachment_id)

    # --------------------------- Desconectar --------------------------- #
    def detach(self, attachment_id: int) -> None:
        attachment = self._get_or_raise(attachment_id)
        # Borra el archivo solo si ningún otro registro comparte el mismo hash.
        others = self.db.scalar(
            select(MatrixAttachment).where(
                MatrixAttachment.content_sha256 == attachment.content_sha256,
                MatrixAttachment.id != attachment.id,
            )
        )
        if not others:
            Path(attachment.stored_path).unlink(missing_ok=True)
        self.db.delete(attachment)
        self.db.commit()

    # ------------------------------ helpers ---------------------------- #
    def _get_or_raise(self, attachment_id: int) -> MatrixAttachment:
        attachment = self.db.get(MatrixAttachment, attachment_id)
        if attachment is None:
            raise LookupError(f"Matriz adjunta {attachment_id} no encontrada")
        return attachment

    def _summarize(self, matrix: ParsedMatrix) -> MatrixPreview:
        acc: dict[str, list] = defaultdict(lambda: [0, Decimal("0")])
        for item in matrix.items:
            acc[item.account_name][0] += 1
            acc[item.account_name][1] += sum(item.monthly_budget)
        by_account = [
            AccountBreakdown(account_name=name, item_count=n, total_annual=tot)
            for name, (n, tot) in acc.items()
        ]
        return MatrixPreview(
            fiscal_year=self.params.organization.fiscal_year,
            periods=len(self.params.period_labels),
            item_count=len(matrix.items),
            total_annual=matrix.total_annual,
            by_account=by_account,
        )
