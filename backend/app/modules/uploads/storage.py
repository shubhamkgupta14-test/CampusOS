"""Private attachment storage; paths never originate from client filenames."""

import asyncio
import shutil
import uuid
from io import BytesIO
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from fastapi import HTTPException
from app.core.config import BACKEND_DIR, get_settings


def storage_root():
    root = get_settings().document_storage_dir
    return (root if root.is_absolute() else BACKEND_DIR / root).resolve()


def school_directory(school_id):
    root = storage_root()
    directory = (root / str(uuid.UUID(str(school_id)))).resolve()
    if directory.parent != root:
        raise HTTPException(400, "Invalid storage location")
    return directory


def document_path(school_id, key):
    directory = school_directory(school_id)
    path = (directory / key).resolve()
    if path.parent != directory:
        raise HTTPException(400, "Invalid document location")
    return path


def inspect_file(raw, filename):
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
            raise HTTPException(422, "Choose a valid PDF document")
        return "application/pdf", ".pdf"
    formats = {
        ".jpg": ("JPEG", "image/jpeg"),
        ".jpeg": ("JPEG", "image/jpeg"),
        ".png": ("PNG", "image/png"),
        ".webp": ("WEBP", "image/webp"),
    }
    if suffix not in formats:
        raise HTTPException(422, "Use PDF, PNG, JPEG or WebP documents")
    try:
        with Image.open(BytesIO(raw)) as image:
            if (
                image.format != formats[suffix][0]
                or image.width * image.height > 25000000
                or image.width > 10000
                or image.height > 10000
            ):
                raise ValueError("Unsupported image")
            image.verify()
    except (
        ValueError,
        OSError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
    ) as exc:
        raise HTTPException(422, "Choose a valid image up to 25 megapixels") from exc
    return formats[suffix][1], ".jpg" if suffix == ".jpeg" else suffix


async def remove_school_files(school_id):
    directory = school_directory(school_id)
    if directory.exists():
        await asyncio.to_thread(shutil.rmtree, directory)
