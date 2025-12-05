import os
from typing import Iterator

def extract_text_from_file(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == '.txt':
        return _read_txt(path)
    if ext == '.pdf':
        return _read_pdf(path)
    if ext in ('.pptx', '.ppt'):
        return _read_pptx(path)
    if ext in ('.docx', '.doc'):
        return _read_docx(path)
    raise ValueError(f'Unsupported file type: {ext}')


def _read_txt(path: str) -> str:
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def _read_pdf(path: str) -> str:
    # Primary extraction using PyPDF2
    texts = []
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(path)
        for page in reader.pages:
            try:
                t = page.extract_text()
            except Exception:
                t = None
            if t:
                texts.append(t)
    except Exception:
        # If PyPDF2 is not installed or fails, we'll attempt pdfplumber below
        texts = []

    full_text = '\n'.join(texts).strip()
    if full_text:
        return full_text

    # Fallback: try pdfplumber (better extraction for some PDFs)
    try:
        import pdfplumber
    except Exception:
        raise RuntimeError('Could not extract text from PDF. Install "pdfplumber" for improved PDF extraction or provide a text-based PDF.')

    try:
        with pdfplumber.open(path) as pdf:
            parts = []
            for page in pdf.pages:
                try:
                    t = page.extract_text()
                except Exception:
                    t = None
                if t:
                    parts.append(t)
        return '\n'.join(parts)
    except Exception as e:
        raise RuntimeError(f'Failed to extract text from PDF using pdfplumber: {e}') from e


def _read_pptx(path: str) -> str:
    try:
        from pptx import Presentation
    except Exception as e:
        raise RuntimeError('python-pptx is required to read PPTX files. Install from requirements.') from e

    prs = Presentation(path)
    texts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, 'text'):
                try:
                    if shape.text and shape.text.strip():
                        texts.append(shape.text)
                except Exception:
                    pass
    return '\n'.join(texts)


def _read_docx(path: str) -> str:
    try:
        import docx
    except Exception as e:
        raise RuntimeError('python-docx is required to read DOCX files. Install from requirements.') from e

    doc = docx.Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
    return '\n'.join(paragraphs)


def chunk_text(text: str, max_chars: int = 3000) -> Iterator[str]:
    """Yield text chunks no longer than max_chars, trying to split on paragraph or sentence boundaries."""
    if not text:
        return
    start = 0
    length = len(text)
    while start < length:
        end = min(start + max_chars, length)
        if end < length:
            # try to backtrack to a newline or sentence end
            sep_pos = text.rfind('\n', start, end)
            if sep_pos <= start:
                sep_pos = text.rfind('. ', start, end)
            if sep_pos > start:
                end = sep_pos + 1
        yield text[start:end].strip()
        start = end


def save_audio_edge(text: str, out_path: str, voice: str = 'en-US-AriaNeural', use_ssml: bool = False):
    """Save speech audio using edge-tts (async) to out_path (mp3).

    This is a synchronous wrapper around edge-tts Communicate.save().
    """
    try:
        import asyncio
        import edge_tts
    except Exception as e:
        raise RuntimeError('edge-tts is required for neural TTS. Install with pip install edge-tts') from e

    async def _save():
        # If use_ssml is True, caller is expected to pass full SSML in `text`.
        ssml_or_text = text if use_ssml else f"<speak><voice name=\"{voice}\">{text}</voice></speak>"
        # edge-tts requires a voice string parameter; pass `voice` explicitly.
        communicate = edge_tts.Communicate(ssml_or_text, voice)
        await communicate.save(out_path)

    try:
        asyncio.run(_save())
    except Exception as e:
        raise RuntimeError(f'edge-tts failed to save audio: {e}') from e
