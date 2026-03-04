import re

import openpyxl
from openpyxl.styles import PatternFill, Font, Border, Side, Alignment

from model.ExportRow import ExportRow


class ExcelExporter:
    """Exports a list of ExportRow objects to a formatted ``.xlsx`` file."""

    # Matches control characters that are illegal in Excel cell values.
    _ILLEGAL_CHARACTERS_RE = re.compile(
        r'[\000-\010]|[\013-\014]|[\016-\037]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]'
    )

    def _sanitize_value(self, value) -> str:
        """Strip characters that are illegal in Excel cell values.

        Args:
            value: The raw cell value to sanitize.

        Returns:
            str: A clean string safe for writing into an Excel cell.
        """
        if value is None:
            return ""
        if not isinstance(value, str):
            return str(value)
        return self._ILLEGAL_CHARACTERS_RE.sub("", value)

    def export(self, rows: list[ExportRow], output_path: str) -> None:
        """Write export rows to a styled Excel workbook and save it to disk.

        Creates a single worksheet named ``"Failed Tests"`` with a formatted
        header row and auto-sized columns. Comment and link columns have text
        wrapping enabled.

        Args:
            rows: The data rows to write into the workbook.
            output_path: Destination file path for the generated ``.xlsx`` file.
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Failed Tests"

        headers = ["No", "PR No", "Comment", "Link"]
        header_fill = PatternFill("solid", start_color="4472C4")
        header_font = Font(color="FFFFFF", bold=True)
        border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin")
        )

        for col, text in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=text)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = border

        for idx, row_data in enumerate(rows, 2):
            vals = [
                row_data.no,
                row_data.pr_number,
                self._sanitize_value(row_data.comment),
                self._sanitize_value(row_data.link)
            ]
            for col, val in enumerate(vals, 1):
                cell = ws.cell(row=idx, column=col, value=val)
                cell.border = border
                cell.alignment = Alignment(vertical="top", wrap_text=(col == 3 or col == 4))

        ws.column_dimensions["A"].width = 5
        ws.column_dimensions["B"].width = 10
        ws.column_dimensions["C"].width = 80
        ws.column_dimensions["D"].width = 50

        wb.save(output_path)
