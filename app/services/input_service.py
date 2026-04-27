from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from app.core.exceptions import InputFileError


class InputWorkbookService:
    def read_books(self, path: Path, *, max_bytes: int | None = None) -> list[dict[str, Any]]:
        if not path.exists():
            raise InputFileError(
                "Input Excel file was not found.",
                details={"path": str(path)},
            )
        if max_bytes is not None and path.stat().st_size > max_bytes:
            raise InputFileError(
                "Input Excel file is too large.",
                details={"path": str(path), "max_bytes": max_bytes},
            )

        try:
            workbook = load_workbook(path, read_only=True, data_only=True)
            sheet = workbook["Book Requests"]
        except KeyError as exc:
            raise InputFileError(
                "Input workbook must contain a 'Book Requests' sheet.",
                details={"path": str(path), "required_sheet": "Book Requests"},
            ) from exc
        except Exception as exc:
            raise InputFileError(
                "Input workbook could not be opened.",
                details={"path": str(path)},
            ) from exc

        headers = [cell.value for cell in sheet[1]]
        required_headers = {"title", "notes_on_outline_before"}
        missing_headers = required_headers - set(headers)
        if missing_headers:
            raise InputFileError(
                "Input workbook is missing required columns.",
                details={"path": str(path), "missing_headers": sorted(missing_headers)},
            )

        rows: list[dict[str, Any]] = []

        for row_number, values in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            row = dict(zip(headers, values, strict=False))
            if not row.get("title"):
                continue
            row["source_row_number"] = row_number
            requested_formats = row.get("requested_output_formats") or "docx,pdf,txt"
            row["requested_output_formats"] = [
                item.strip().lower()
                for item in str(requested_formats).split(",")
                if item and item.strip()
            ]
            rows.append(row)

        return rows
