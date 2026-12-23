import io

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen import canvas


def cleaned_excel(df: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned")
    return output.getvalue()


def cleaned_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def analysis_pdf(summary: dict, history: list[dict], insights: list[str]) -> bytes:
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    width, height = A4
    styles = getSampleStyleSheet()
    y = height - 50
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "DataInsight Studio - Rapport d'analyse")
    y -= 35
    pdf.setFont("Helvetica", 10)
    for key, value in summary.items():
        pdf.drawString(50, y, f"{key}: {value}")
        y -= 18
    y -= 10
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Operations:")
    y -= 20
    pdf.setFont("Helvetica", 9)
    for operation in history:
        line = " - " + str(operation)
        pdf.drawString(50, y, line[:120])
        y -= 16
    y -= 10
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Principaux insights:")
    y -= 20
    pdf.setFont("Helvetica", 9)
    for insight in insights:
        pdf.drawString(50, y, "- " + insight[:120])
        y -= 16
    pdf.save()
    return output.getvalue()
