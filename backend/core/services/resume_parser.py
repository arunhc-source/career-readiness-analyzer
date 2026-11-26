"""Extract plain text from uploaded resumes (PDF, DOCX or TXT)."""
import os

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class ResumeParseError(Exception):
    pass


def extract_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeParseError("Unsupported file type. Upload a PDF, DOCX or TXT file.")
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
        if ext == ".docx":
            import docx
            d = docx.Document(path)
            parts = [p.text for p in d.paragraphs]
            for table in d.tables:
                for row in table.rows:
                    parts.extend(c.text for c in row.cells)
            return "\n".join(parts)
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except ResumeParseError:
        raise
    except Exception as exc:  # corrupt / encrypted files
        raise ResumeParseError(f"Could not read the file: {exc}") from exc
