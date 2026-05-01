from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .backends import DoclingBackend, DoclingBackendConfig, MissingDoclingDependenciesError
from .discovery import find_supported_files
from .output import save_output
from .parsing import parse_ocr_languages, parse_page_range


def run_convert(args: argparse.Namespace) -> int:
    if args.disable_ocr and args.force_ocr:
        print("Cannot use --force-ocr together with --disable-ocr.", file=sys.stderr)
        return 2
    if args.num_threads < 1:
        print("--num-threads must be >= 1.", file=sys.stderr)
        return 2

    try:
        files = find_supported_files(args.inputs, args.recursive)
    except FileNotFoundError as error:
        print(str(error), file=sys.stderr)
        return 2

    if not files:
        print("No valid files found to convert.", file=sys.stderr)
        return 1

    try:
        page_range = parse_page_range(args.page_range)
    except (TypeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2

    ocr_languages = parse_ocr_languages(args.ocr_langs)
    output_dir = Path(args.output_dir).expanduser().resolve()

    if args.dry_run:
        print(f"Planned conversion for {len(files)} file(s) to {output_dir}")
        print(
            "Docling CPU config: "
            f"threads={args.num_threads}, disable_ocr={args.disable_ocr}, "
            f"force_ocr={args.force_ocr}, table_structure={args.enable_table_structure}"
        )
        for index, file_path in enumerate(files, start=1):
            print(f"[{index}/{len(files)}] {file_path}")
        return 0

    try:
        backend = DoclingBackend(
            file_extensions={file_path.suffix.lower() for file_path in files},
            config=DoclingBackendConfig(
                num_threads=args.num_threads,
                disable_ocr=args.disable_ocr,
                force_ocr=args.force_ocr,
                enable_table_structure=args.enable_table_structure,
                ocr_languages=ocr_languages,
            ),
        )
    except MissingDoclingDependenciesError as error:
        print(str(error), file=sys.stderr)
        if error.__cause__:
            print(f"Import error: {error.__cause__}", file=sys.stderr)
        return 127

    output_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    total = len(files)

    for index, file_path in enumerate(files, start=1):
        print(f"[{index}/{total}] Converting: {file_path}")
        result = backend.convert(file_path=file_path, page_range=page_range)
        if result.status == "failed":
            failures += 1
            print(f"  -> Conversion error: {file_path}", file=sys.stderr)
            for error in result.errors:
                print(f"     [{error.component}] {error.message}", file=sys.stderr)
            if not args.continue_on_error:
                return 1
            continue

        if result.document is None:
            failures += 1
            print(
                f"  -> Conversion produced no document object: {file_path}",
                file=sys.stderr,
            )
            if not args.continue_on_error:
                return 1
            continue

        output_path = save_output(
            document=result.document,
            output_format=args.output_format,
            output_dir=output_dir,
            stem=file_path.stem,
        )
        print(f"  -> Saved: {output_path}")

    if failures:
        print(f"Completed with errors: {failures}/{total} files failed.", file=sys.stderr)
        return 1

    print(f"Completed: successfully converted {total} files to {output_dir}")
    return 0
