"""Multipart file normalization for Starvell uploads."""

from __future__ import annotations

from dataclasses import dataclass
from os import PathLike
from pathlib import Path
from typing import Any

MAX_IMAGE_BYTES = 5 * 1024 * 1024

_MAGIC = (
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"GIF87a", "image/gif", ".gif"),
    (b"GIF89a", "image/gif", ".gif"),
)
_EXT_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
}


@dataclass(frozen=True)
class UploadFile:
    filename: str
    content: bytes
    content_type: str

    def field(self) -> tuple[str, bytes, str]:
        return (self.filename, self.content, self.content_type)


def sniff_mime(data: bytes) -> str | None:
    for prefix, mime, _ext in _MAGIC:
        if data.startswith(prefix):
            return mime
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "video/mp4"
    if data.startswith(b"\x1aE\xdf\xa3"):
        return "video/webm"
    return None


def _mime_for(filename: str, data: bytes, explicit: str | None) -> str:
    if explicit:
        return explicit
    sniffed = sniff_mime(data)
    if sniffed:
        return sniffed
    suffix = Path(filename).suffix.lower()
    return _EXT_MIME.get(suffix, "application/octet-stream")


def _read_content(content: Any) -> bytes:
    if isinstance(content, (bytes, bytearray, memoryview)):
        return bytes(content)
    if hasattr(content, "read"):
        data = content.read()
        if isinstance(data, str):
            return data.encode()
        return bytes(data)
    raise TypeError("file content must be bytes or a readable file object")


def normalize_file(value: Any) -> UploadFile:
    """Accept bytes, a path, ``(filename, content[, content_type])`` or a file object."""
    if isinstance(value, UploadFile):
        return value
    explicit_type: str | None = None
    if isinstance(value, tuple):
        if len(value) == 2:
            filename, content = value
        elif len(value) == 3:
            filename, content, explicit_type = value
        else:
            raise TypeError("file tuple must be (filename, content[, content_type])")
        data = _read_content(content)
        return UploadFile(
            filename=str(filename),
            content=data,
            content_type=_mime_for(str(filename), data, explicit_type),
        )
    if isinstance(value, (str, PathLike)):
        path = Path(value)
        data = path.read_bytes()
        return UploadFile(
            filename=path.name,
            content=data,
            content_type=_mime_for(path.name, data, None),
        )
    if isinstance(value, (bytes, bytearray, memoryview)):
        data = bytes(value)
        mime = sniff_mime(data) or "application/octet-stream"
        ext = next((ext for _p, m, ext in _MAGIC if m == mime), None)
        if ext is None:
            ext = {
                "video/mp4": ".mp4",
                "video/webm": ".webm",
                "image/webp": ".webp",
            }.get(mime, ".bin")
        return UploadFile(filename=f"file{ext}", content=data, content_type=mime)
    if hasattr(value, "read"):
        name = str(getattr(value, "name", "file") or "file")
        data = _read_content(value)
        return UploadFile(
            filename=Path(name).name,
            content=data,
            content_type=_mime_for(name, data, None),
        )
    raise TypeError(f"unsupported file value: {type(value)!r}")


def normalize_image(value: Any) -> UploadFile:
    upload = normalize_file(value)
    if len(upload.content) > MAX_IMAGE_BYTES:
        raise ValueError("image exceeds 5 MiB")
    if not upload.content_type.startswith("image/"):
        raise ValueError("file is not an image")
    return upload


def normalize_images(values: Any) -> list[UploadFile]:
    if values is None:
        return []
    if isinstance(values, (bytes, bytearray, memoryview, str, PathLike)) or hasattr(values, "read"):
        return [normalize_file(values)]
    return [normalize_file(item) for item in values]


def normalize_media(value: Any) -> UploadFile:
    return normalize_file(value)
