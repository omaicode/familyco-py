from __future__ import annotations

from pathlib import Path

from .constants import SUPPORTED_EXTENSIONS


def find_supported_files(input_paths: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for raw_path in input_paths:
        path = Path(raw_path).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(f"Path not found: {raw_path}")

        if path.is_file():
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(path)
            continue

        iterator = path.rglob("*") if recursive else path.glob("*")
        for item in iterator:
            if item.is_file() and item.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(item.resolve())

    return sorted(set(files))
