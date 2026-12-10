"""Generate the PDF shown in the booking confirmation preview."""
from functools import lru_cache
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HEADING = "Спорткомплекс МГТУ им. Н. Э. Баумана"
PDF_FONT = "SportsComplex"
FONT_PATHS = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


@lru_cache(maxsize=1)
def register_font():
    for filename in FONT_PATHS:
        if Path(filename).is_file():
            pdfmetrics.registerFont(TTFont(PDF_FONT, filename))
            return
    raise OSError("Для русского текста в PDF установите шрифт Arial или DejaVu Sans.")


def save_confirmation(filename, heading, fields, theme):
    register_font()
    target = Path(filename)
    ink = colors.HexColor(theme["ink"])
    muted = colors.HexColor(theme["muted"])
    line = colors.HexColor(theme["line"])
    body = ParagraphStyle("Body", fontName=PDF_FONT, fontSize=12, leading=17,
                          textColor=ink, alignment=TA_LEFT, splitLongWords=True)
    label = ParagraphStyle("Label", parent=body, fontSize=10, textColor=muted)
    title = ParagraphStyle("Title", parent=body, fontSize=22, leading=28)
    table = Table([[Paragraph(escape(key), label), Paragraph(escape(str(value)), body)]
                   for key, value in fields], colWidths=(137, 333))
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LINEABOVE", (0, 0), (-1, 0), 0.6, line),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, line),
    ]))
    # Replace the destination only after the complete document has been written.
    with NamedTemporaryFile(dir=target.parent, suffix=".pdf", delete=False) as file:
        temporary = Path(file.name)
    try:
        document = SimpleDocTemplate(str(temporary), pagesize=A4, title=heading, author=HEADING,
                                     leftMargin=56, rightMargin=56)
        document.build([
            Paragraph(escape(HEADING.upper()), label), Spacer(1, 22),
            Paragraph(escape(heading), title), Spacer(1, 20), table,
        ])
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
