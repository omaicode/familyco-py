from __future__ import annotations

from pathlib import Path
from typing import Any


def save_output(document: Any, output_format: str, output_dir: Path, stem: str) -> Path:
    if output_format == "json":
        output_path = output_dir / f"{stem}.json"
        document.save_as_json(filename=output_path)
        return output_path

    if output_format == "html":
        output_path = output_dir / f"{stem}.html"
        document.save_as_html(filename=output_path, split_page_view=False)
        return output_path

    output_path = output_dir / f"{stem}.md"
    document.save_as_markdown(filename=output_path)
    return output_path
