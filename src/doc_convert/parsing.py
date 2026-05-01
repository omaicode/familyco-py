from __future__ import annotations

import sys


def parse_page_range(raw_page_range: str | None) -> tuple[int, int]:
    if not raw_page_range:
        return (1, sys.maxsize)

    value = raw_page_range.strip()
    if not value:
        return (1, sys.maxsize)

    if "," in value:
        raise ValueError(
            'Docling only supports one contiguous range. Use formats like "5" or "3-10".'
        )

    if "-" not in value:
        page = int(value)
        if page < 1:
            raise ValueError("Page index must be >= 1.")
        return (page, page)

    start_raw, end_raw = value.split("-", maxsplit=1)
    start = int(start_raw.strip())
    end = int(end_raw.strip())
    if start < 1 or end < start:
        raise ValueError("Invalid page range. Expected start >= 1 and end >= start.")
    return (start, end)


def parse_ocr_languages(raw_ocr_languages: str) -> list[str]:
    tokens = [
        token.strip()
        for token in raw_ocr_languages.replace(";", ",").split(",")
        if token.strip()
    ]
    return tokens or ["english"]
