"""PDF export of result tables (used by the "Export" button of Datasheet Figures of Merit)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
RED = (94, 15, 15)          # table header colour used on the site (branding "thead")
STRIPE = (250, 244, 244)


def table_pdf(title: str, rows: list[dict], subtitle_lines: list[str] | None = None,
              col_widths: tuple[float, ...] | None = None) -> bytes:
    """A one-table A4 PDF: title, a few context lines, then the table with a header row."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_font("DejaVu", "", str(FONT_DIR / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
    pdf.add_page()

    pdf.set_font("DejaVu", "B", 15)
    pdf.set_text_color(*RED)
    pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(70, 70, 70)
    pdf.set_font("DejaVu", "", 9)
    for line in (subtitle_lines or []):
        pdf.multi_cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 5, "Exported " + datetime.now().strftime("%Y-%m-%d %H:%M") + " from the FPI Temperature Sensor Lab.",
                   new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_text_color(0, 0, 0)

    cols = list(rows[0]) if rows else []
    pdf.set_font("DejaVu", "", 8.5)
    with pdf.table(
        col_widths=col_widths, line_height=4.6, padding=1.6,
        headings_style=FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=RED),
        cell_fill_color=STRIPE, cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES",
        text_align="LEFT",
    ) as table:
        table.row(cols)
        for r in rows:
            table.row([str(r[c]) for c in cols])
    return bytes(pdf.output())
