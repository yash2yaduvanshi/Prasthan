"""Get text out of an uploaded offer: photo, screenshot, PDF, Word file or plain text."""
from __future__ import annotations

import io
import re
import shutil
import zipfile
from functools import lru_cache
from pathlib import Path

import pypdfium2 as pdfium
import pytesseract
from docx import Document
from PIL import Image, ImageOps

from .config import settings

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 8
MAX_CHARS = 20_000
Image.MAX_IMAGE_PIXELS = 40_000_000


class UnreadableFile(Exception):
    """The message is shown to the person."""


@lru_cache(maxsize=1)
def _languages() -> str:
    """The wanted OCR languages that are installed, such as "eng+hin"."""
    windows = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")  # its installer does not add itself to PATH
    if not shutil.which("tesseract") and windows.exists():
        pytesseract.pytesseract.tesseract_cmd = str(windows)
    installed = set(pytesseract.get_languages())
    return "+".join(x for x in settings.ocr_languages.split("+") if x in installed) or "eng"


def photos_supported() -> bool:
    """Whether this server can read photos. If not, the web app reads them in the browser."""
    try:
        _languages()
        return True
    except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError, OSError):
        return False


def _ocr(image: Image.Image) -> str:
    image = ImageOps.grayscale(ImageOps.exif_transpose(image).convert("RGB"))
    if image.resize((1, 1)).getpixel((0, 0)) < 110:  # dark-mode screenshot
        image = ImageOps.invert(image)
    if image.width < 1400:
        scale = min(3, 1400 / image.width)
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    elif image.width > 3000:
        image.thumbnail((3000, 6000))
    return pytesseract.image_to_string(image, lang=_languages(), config="--psm 6", timeout=40)


def _pdf(data: bytes) -> str:
    pdf = pdfium.PdfDocument(data)
    try:
        parts = []
        for index in range(min(len(pdf), MAX_PAGES)):
            text = pdf[index].get_textpage().get_text_range()
            if len(text.strip()) < 40:  # a scan: no text layer, so read the picture
                text = _ocr(pdf[index].render(scale=2).to_pil())
            parts.append(text)
        return "\n".join(parts)
    finally:
        pdf.close()


def _docx(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as bundle:
        if sum(i.file_size for i in bundle.infolist()) > 60 * 1024 * 1024:
            raise UnreadableFile("This Word file is too large to open.")
    doc = Document(io.BytesIO(data))
    lines = [p.text for p in doc.paragraphs]
    lines += [" : ".join(dict.fromkeys(c.text.strip() for c in row.cells)) for table in doc.tables for row in table.rows]
    return "\n".join(lines)


def read_file(data: bytes) -> str:
    """Type is decided from the content, never from the file name."""
    if len(data) > MAX_BYTES:
        raise UnreadableFile("This file is larger than 10 MB. Send a photo or a smaller file.")
    try:
        if data.startswith(b"%PDF"):
            text = _pdf(data)
        elif data.startswith(b"PK\x03\x04"):
            text = _docx(data)
        elif data[:3] == b"\xff\xd8\xff" or data.startswith(b"\x89PNG") or data[8:12] == b"WEBP":
            text = _ocr(Image.open(io.BytesIO(data)))
        else:
            text = data.decode("utf-8")
            if "\x00" in text:
                raise UnreadableFile("We can read photos, PDF, Word and text files.")
    except UnreadableFile:
        raise
    except pytesseract.TesseractNotFoundError:
        raise UnreadableFile("This file is a scan, and this server cannot read scans. Add a photo or screenshot of it instead.") from None
    except UnicodeDecodeError:
        raise UnreadableFile("We can read photos, PDF, Word and text files.") from None
    except Exception:
        raise UnreadableFile("We could not open this file. Try a clear photo, or type the message in.") from None
    return clean(text)


def clean(text: str) -> str:
    text = re.sub(r"[​-‏‪-‮﻿]", "", text).replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t ]+", " ", text)).strip()[:MAX_CHARS]
