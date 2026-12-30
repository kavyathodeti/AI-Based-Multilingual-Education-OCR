"""
Module 9 - Export Module
---------------------------
Packages the final educational output (OCR text, translation, explanation,
summary, important points) into downloadable PDF and DOCX files.
The MP3 produced by tts_utils.py is already a ready-to-download file.
"""

import os
import uuid

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem


class ExportError(Exception):
    pass


def _new_filepath(output_dir, ext):
    os.makedirs(output_dir, exist_ok=True)
    filename = f"result_{uuid.uuid4().hex[:10]}.{ext}"
    return os.path.join(output_dir, filename)


def export_to_pdf(result, output_dir="outputs"):
    """
    result: dict with keys ocr_text, detected_language, translated_text,
            explanation, summary, points (list)
    Returns path to the generated PDF.
    """
    try:
        filepath = _new_filepath(output_dir, "pdf")
        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                 topMargin=0.8 * inch, bottomMargin=0.8 * inch)
        styles = getSampleStyleSheet()
        heading = ParagraphStyle("Heading2b", parent=styles["Heading2"], spaceBefore=14)
        body = ParagraphStyle("Body", parent=styles["BodyText"], leading=16)

        story = [Paragraph("AI-Based Multilingual Education Through OCR", styles["Title"]),
                 Spacer(1, 12)]

        def add_section(title, content):
            story.append(Paragraph(title, heading))
            safe = (content or "Not available").replace("\n", "<br/>")
            story.append(Paragraph(safe, body))

        add_section("Detected Language", result.get("detected_language", "N/A"))
        add_section("Original OCR Text", result.get("ocr_text", ""))
        add_section("Translated Text", result.get("translated_text", ""))
        add_section("AI Explanation", result.get("explanation", ""))
        add_section("Summary", result.get("summary", ""))

        story.append(Paragraph("Important Points", heading))
        points = result.get("points") or []
        if points:
            story.append(ListFlowable(
                [ListItem(Paragraph(p, body)) for p in points], bulletType="bullet"
            ))
        else:
            story.append(Paragraph("Not available", body))

        doc.build(story)
        return filepath
    except Exception as exc:
        raise ExportError(f"Could not generate PDF export: {exc}")


def export_to_docx(result, output_dir="outputs"):
    """Same content as export_to_pdf, as a .docx file."""
    try:
        filepath = _new_filepath(output_dir, "docx")
        doc = Document()
        doc.add_heading("AI-Based Multilingual Education Through OCR", level=0)

        def add_section(title, content):
            doc.add_heading(title, level=1)
            p = doc.add_paragraph(content or "Not available")
            p.style.font.size = Pt(11)

        add_section("Detected Language", result.get("detected_language", "N/A"))
        add_section("Original OCR Text", result.get("ocr_text", ""))
        add_section("Translated Text", result.get("translated_text", ""))
        add_section("AI Explanation", result.get("explanation", ""))
        add_section("Summary", result.get("summary", ""))

        doc.add_heading("Important Points", level=1)
        points = result.get("points") or []
        if points:
            for pt in points:
                doc.add_paragraph(pt, style="List Bullet")
        else:
            doc.add_paragraph("Not available")

        doc.save(filepath)
        return filepath
    except Exception as exc:
        raise ExportError(f"Could not generate DOCX export: {exc}")
