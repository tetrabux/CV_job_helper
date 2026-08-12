import os
from pypdf import PdfReader
import docx

CV_EXTS = (".pdf", ".docx")
JOB_EXTS = (".pdf", ".docx", ".txt")


def read_pdf(path):
    reader = PdfReader(path)
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    return "\n".join(parts).strip()


def read_txt(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def read_docx(path):
    document = docx.Document(path)
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" ".join(cell.text for cell in row.cells))
    return "\n".join(parts).strip()


def read_file(path):
    lower = path.lower()
    if lower.endswith(".pdf"):
        return read_pdf(path)
    if lower.endswith(".docx"):
        return read_docx(path)
    if lower.endswith(".txt"):
        return read_txt(path)
    return ""


def list_files(folder, allowed):
    paths = {}
    skipped = []
    if not os.path.isdir(folder):
        return paths, skipped
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        if name.startswith("."):
            continue
        if name.lower().endswith(allowed):
            paths[name] = path
        else:
            skipped.append(name)
    return paths, skipped


def load_folder(folder, allowed):
    docs = {}
    paths, skipped = list_files(folder, allowed)
    for name, path in paths.items():
        text = read_file(path)
        if text:
            docs[name] = text
    return docs, skipped
