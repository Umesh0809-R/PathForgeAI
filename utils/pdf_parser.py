"""PDF resume extraction and sample PDF resume generation utilities."""

import io
from pathlib import Path
from typing import BinaryIO, Tuple, Union

from pypdf import PdfReader


def extract_text_from_pdf(source: Union[str, Path, bytes, BinaryIO]) -> Tuple[str, int]:
    """Extract text and page count from a PDF file path, bytes, or file-like stream.

    Returns:
        (extracted_text, page_count)
    Raises:
        ValueError: If the PDF is empty, encrypted without password, or unreadable.
    """
    try:
        if isinstance(source, (str, Path)):
            reader = PdfReader(str(source))
        elif isinstance(source, bytes):
            reader = PdfReader(io.BytesIO(source))
        else:
            if hasattr(source, "seek"):
                source.seek(0)
            reader = PdfReader(source)

        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ValueError("PDF is password-protected and cannot be parsed.") from exc

        pages_text = []
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages_text.append(text.strip())

        combined = "\n\n".join(pages_text).strip()
        if not combined:
            raise ValueError(
                "No extractable text found in PDF. Ensure the PDF contains selectable text rather than scanned images."
            )
        return combined, len(reader.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Failed to read PDF file: {exc}") from exc


def generate_sample_resume_pdf(
    output_path: Union[str, Path],
    full_name: str = "Alex Rivera",
    email: str = "alex.rivera@careersphere.edu",
    degree: str = "B.Tech in Artificial Intelligence & Data Science (2026)",
    skills: str = "Python, Scikit-Learn, Pandas, SQL, Statistics, Git, PyTorch, Docker",
    experience: str = (
        "Machine Learning Intern at NovaData Analytics (May 2025 - Aug 2025): "
        "Built customer churn classification models in Python and Scikit-Learn, "
        "automated SQL feature pipelines, and improved ROC-AUC by 9%."
    ),
    projects: str = (
        "1. CareerSphere Multi-Agent AI System: Engineered TF-IDF job matching and "
        "autonomous task scheduling using Python, Scikit-Learn, and SQLite.\n"
        "2. Neural Image Classifier: Trained CNN models in PyTorch with data augmentation."
    ),
) -> Path:
    """Create a clean text-selectable PDF resume for testing and demonstration."""
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, full_name, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Email: {email} | Portfolio: github.com/alexrivera-ai", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    sections = [
        ("EDUCATION", degree),
        ("TECHNICAL & SOFT SKILLS", skills),
        ("EXPERIENCE", experience),
        ("PROJECTS", projects),
    ]
    for heading, body in sections:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, heading, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, body)
        pdf.ln(3)

    pdf.output(str(path))
    return path
