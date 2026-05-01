from __future__ import annotations

import argparse
import os

from .base import Command
from ..constants import OUTPUT_FORMATS
from ..service import run_convert


def configure_parser(parser: argparse.ArgumentParser) -> None:
    parser.description = "Convert documents to Markdown/JSON/HTML using Docling + RapidOCR."
    parser.add_argument("inputs", nargs="+", help="List of input files/directories.")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="output",
        help="Directory to save converted files (default: ./output).",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recursively scan directories for input files.",
    )
    parser.add_argument(
        "--output-format",
        default="markdown",
        choices=OUTPUT_FORMATS,
        help="Output format for converted documents.",
    )
    parser.add_argument(
        "--page-range",
        help='Single contiguous page range, e.g. "3-10" or "5" (1-based).',
    )
    parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="Force full-page OCR.",
    )
    parser.add_argument(
        "--disable-ocr",
        action="store_true",
        help="Disable OCR entirely.",
    )
    parser.add_argument(
        "--ocr-langs",
        default="english",
        help="OCR languages (comma/semicolon separated), default: english.",
    )
    parser.add_argument(
        "--num-threads",
        type=int,
        default=max(1, os.cpu_count() or 1),
        help="CPU threads used by Docling inference (default: all logical cores).",
    )
    parser.add_argument(
        "--enable-table-structure",
        action="store_true",
        help="Enable table-structure extraction (slower on CPU).",
    )
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Continue converting other files if an error occurs.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print conversion plan without executing.",
    )


def build_command() -> Command:
    return Command(
        name="convert",
        help_text="Convert documents with Docling backend.",
        configure_parser=configure_parser,
        run=run_convert,
    )
