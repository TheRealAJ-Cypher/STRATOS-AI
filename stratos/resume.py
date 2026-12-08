import fitz

def extract_resume_text(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    data = uploaded_file.getvalue()
    doc = fitz.open(stream=data, filetype="pdf")
    pages = [page.get_text("text") for page in doc]
    text = "\n".join(pages).strip()
    if not text:
        raise ValueError("No selectable text found. This PDF may be scanned; OCR is not included in v1.")
    return text[:30000]
