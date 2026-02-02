from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

REPORT_TXT = Path("test_report_output.txt")
OUTPUT_PDF = Path("delivery_note.pdf")


def main():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []
    if REPORT_TXT.exists():
        lines = REPORT_TXT.read_text(encoding="utf-8").splitlines()

    c = canvas.Canvas(str(OUTPUT_PDF), pagesize=A4)
    width, height = A4

    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Bon de livraison des tests")
    y -= 20
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Généré le : {now}")
    y -= 30

    for line in lines:
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 10)
        c.drawString(50, y, line[:120])
        y -= 14

    c.save()
    print(f"PDF généré : {OUTPUT_PDF.resolve()}")


if __name__ == "__main__":
    main()
