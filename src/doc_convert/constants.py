from __future__ import annotations

from typing import Final

SUPPORTED_EXTENSIONS: Final[set[str]] = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
    ".docx",
    ".pptx",
    ".xlsx",
    ".html",
    ".htm",
    ".md",
    ".txt",
    ".csv",
    ".adoc",
    ".asciidoc",
    ".asc",
    ".tex",
    ".latex",
}

OUTPUT_FORMATS: Final[tuple[str, str, str]] = ("markdown", "json", "html")
