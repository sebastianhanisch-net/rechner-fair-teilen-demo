"""PDF-Export (fpdf2, Kernschrift Helvetica: Latin-1). Erst nach Klick erzeugen (DEMO-PLAYBOOK §1c)."""

from fpdf import FPDF

_ERSATZ = {"−": "-", "–": "-", "—": "-", "→": "->", "≥": ">=", "≤": "<=", "Σ": "Summe", "≈": "ca.", "·": "*", "„": '"', "“": '"', "”": '"', "’": "'", "⅓": "1/3", "✓": "ja"}


def latin1(text: str) -> str:
    for k, v in _ERSATZ.items():
        text = text.replace(k, v)
    text = text.replace("**", "").replace("`", "")
    return text.encode("latin-1", errors="replace").decode("latin-1")


def erzeuge_pdf(titel: str, einstellungen: list[str], tabelle: tuple[list[str], list[list[str]]], verdikte: list[str]) -> bytes:
    """Ein Blatt: Titel, Einstellungen, Tabelle (Aufträge je Team und Regel), die Antworten auf die Kernfragen und der Hinweis."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.multi_cell(0, 7, latin1(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, latin1("Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Einstellungen", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for z in einstellungen:
        pdf.multi_cell(0, 5, latin1(z), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    kopf, zeilen = tabelle
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Gleichzeitig laufende Aufträge je Team", new_x="LMARGIN", new_y="NEXT")
    breite = (pdf.w - pdf.l_margin - pdf.r_margin) / len(kopf)
    pdf.set_font("Helvetica", "B", 8)
    for k in kopf:
        pdf.cell(breite, 6, latin1(k)[:24], border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    for z in zeilen:
        for c in z:
            pdf.cell(breite, 5.5, latin1(str(c))[:24], border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Antworten", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for v in verdikte:
        pdf.multi_cell(0, 5, latin1(v), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)
    return bytes(pdf.output())
