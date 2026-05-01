# FamilyCo Python Toolkit CLI

Python CLI support for FamilyCo project.

## Modules

- `doc-convert`: Document conversion and OCR toolkit (powered by Docling).
- (Future) `img-process`: Image processing and analysis toolkit.
- (Future) `summarize`: Document summarization and analysis toolkit.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
```

## Quick Use

```bash
python src/main.py --help
python src/main.py doc-convert ./samples/file.pdf -o ./output
python src/main.py doc-convert ./samples --recursive -o ./output
python src/main.py doc-convert ./samples/scanned.pdf --force-ocr --num-threads 8

# Optional nested command mode for doc-convert
python src/main.py doc-convert convert ./samples/file.pdf -o ./output

# Compatibility mode (routes directly to doc-convert)
python src/main.py ./samples/file.pdf -o ./output
```

## Project Structure

The codebase is refactored into modular layers to support adding more tools in the same CLI.

```text
src/
	main.py                         # Umbrella CLI router for all modules
	toolkit_modules/                # Module provider registry (auto-discovery)
		base.py                       # Shared CliModule contract
		loader.py                     # Discovery + validation
		doc_convert.py                # Provider for doc-convert module
	doc_convert/
		cli.py                        # Command routing (legacy + subcommand mode)
		service.py                    # Conversion workflow orchestration
		discovery.py                  # Input file discovery
		parsing.py                    # CLI value parsing helpers
		output.py                     # Output writer (md/json/html)
		constants.py                  # Supported extensions and constants
		commands/
			base.py                     # Command contract
			convert.py                  # Convert command definition
		backends/
			base.py                     # Backend protocol and result model
			docling.py                  # Docling backend implementation
```

Benefits:

- Use one shared CLI entrypoint for many modules.
- Add new modules without editing `main.py` (provider auto-discovery).
- Keep the current doc conversion behavior unchanged.
- Make it easy to add future commands (for example: preprocess, classify, summarize).
- Isolate heavy third-party dependencies inside backend adapters.

## Add New Module

When adding a new toolkit module (for example `img-process`):

1. Create a new package under `src/` that exposes `main(args) -> int`.
2. Add a provider file under `src/toolkit_modules/` (example: `img_process.py`) with `get_module() -> CliModule`.
3. Run via:

```bash
python src/main.py img-process --help
python src/main.py img-process <args>
```

Provider template:

```python
from __future__ import annotations

from collections.abc import Sequence

from toolkit_modules.base import CliModule


def _run(args: Sequence[str] | None) -> int:
	from img_process import main as img_process_main

	return int(img_process_main(args))


def get_module() -> CliModule:
	return CliModule(
		name="img-process",
		description="Image processing toolkit.",
		run=_run,
	)
```

Important for packaged binaries:

- Run builds via `scripts/build.py` (or `build.sh` / `build.ps1` wrappers), not direct `pyinstaller ...` commands.
- The build script auto-generates `src/toolkit_modules/manifest.py` so frozen binaries can discover providers reliably.

## Parameters

- `inputs`: Input files or folders.
- `-o, --output-dir`: Output folder (default `./output`).
- `-r, --recursive`: Recursive scan if an input is a directory.
- `--output-format`: `markdown|json|html`.
- `--page-range`: Single contiguous page range (`"5"` or `"3-10"`).
- `--force-ocr`: Force full-page OCR.
- `--disable-ocr`: Disable OCR.
- `--ocr-langs`: OCR languages (comma/semicolon separated), default `english`.
- `--num-threads`: CPU threads used by Docling inference.
- `--enable-table-structure`: Enable table extraction (slower on CPU).
- `--continue-on-error`: Continue when one file fails.
- `--dry-run`: Print conversion plan only.

## CPU Tuning Notes

- This CLI pins Docling inference to CPU (`AcceleratorDevice.CPU`) and reuses one `DocumentConverter` instance for all files to avoid model reload overhead.
- Keep `--enable-table-structure` off unless needed for best CPU throughput.

## PyInstaller Size Optimization

If your `dist/` output is multi-GB, the main reason is usually CUDA/GPU packages pulled in by torch.

Use the optimized build script:

```bash
cd /data/projects/familyco-python
bash ./build.sh
```

Cross-platform equivalent commands:

```bash
# Linux / macOS
python3 scripts/build.py --python python3

# Windows (PowerShell)
python scripts/build.py --python python
# or
.\build.ps1 -PythonBin python
```

What this does:

- Builds in an isolated `.venv-build` (cleaner than reusing dev venv).
- Installs dependencies from `requirements.txt` with `--extra-index-url https://download.pytorch.org/whl/cpu`.
- Uninstalls CUDA/NVIDIA/triton packages before packaging.
- Uses optimized spec flags (`optimize=2`, `strip=True`, excludes GPU OCR engines/modules).

Useful build flags:

- `--keep-venv`: reuse `.venv-build` to speed up iteration.
- `--skip-gpu-prune`: skip GPU package cleanup (for debugging).
- `--skip-smoke-test`: skip running generated binary checks.
- `--dry-run`: print steps without executing.

## Cross-Platform Verification

This repository includes CI matrix build checks in `.github/workflows/pyinstaller-matrix.yml`.

On every push/PR (and manual trigger), CI will:

1. Build with PyInstaller on Ubuntu, macOS, and Windows.
2. Run smoke tests on the generated executable:
	- `familyco-py --help`
	- `familyco-py doc-convert README.md --dry-run`
3. Upload `dist/` artifacts per OS.

This is the main safety net to detect OS-specific breakage early.
