from dataclasses import dataclass

@dataclass(frozen=True)
class ExportRow:
    """Represents a single row of data to be written into the Excel export."""

    no: int
    pr_number: int
    comment: str
    link: str