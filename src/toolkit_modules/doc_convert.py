from __future__ import annotations

from collections.abc import Sequence

from .base import CliModule


def _run(args: Sequence[str] | None) -> int:
    from doc_convert import main as doc_convert_main

    return int(doc_convert_main(args))


def get_module() -> CliModule:
    return CliModule(
        name="doc-convert",
        description="Convert PDF/DOC/Image and other documents to Markdown/JSON/HTML.",
        run=_run,
    )
