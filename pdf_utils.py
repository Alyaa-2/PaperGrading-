import os
from pypdf import PdfReader
from docx import Document

def extract_text_from_pdf(uploaded_file) -> str:
    """Extracts text content from an uploaded PDF file."""
    text = ""
    try:
        reader = PdfReader(uploaded_file)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text.strip()

def extract_text_from_docx(uploaded_file) -> str:
    """Extracts text content from an uploaded Word document (.docx)."""
    text = ""
    try:
        doc = Document(uploaded_file)
        for paragraph in doc.paragraphs:
            if paragraph.text:
                text += paragraph.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX: {e}")
    return text.strip()

def extract_text_from_txt(uploaded_file) -> str:
    """Extracts text content from a plain text file (.txt)."""
    try:
        # Read bytes and decode to string safely
        content = uploaded_file.read()
        if isinstance(content, bytes):
            return content.decode("utf-8", errors="ignore").strip()
        return str(content).strip()
    except Exception as e:
        print(f"Error reading TXT: {e}")
        return ""

def extract_file_content(uploaded_file) -> str:
    """
    Dispatcher function that determines file type and calls the appropriate extractor.
    """
    if uploaded_file is None:
        return ""
        
    ext = uploaded_file.name.split(".")[-1].lower()
    
    if ext == "pdf":
        return extract_text_from_pdf(uploaded_file)
    elif ext == "docx":
        return extract_text_from_docx(uploaded_file)
    elif ext == "txt":
        return extract_text_from_txt(uploaded_file)
    else:
        return ""