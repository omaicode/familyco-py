from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CPU_INDEX_URL = "https://download.pytorch.org/whl/cpu"
DEFAULT_SPEC = "familyco-py.spec"
DEFAULT_REQUIREMENTS = "requirements.txt"
BINARY_NAME = "familyco-py"

GPU_PACKAGES = [
    "cuda-bindings",
    "cuda-pathfinder",
    "cuda-toolkit",
    "nvidia-cublas",
    "nvidia-cuda-cupti",
    "nvidia-cuda-nvrtc",
    "nvidia-cuda-runtime",
    "nvidia-cudnn-cu13",
    "nvidia-cufft",
    "nvidia-cufile",
    "nvidia-curand",
    "nvidia-cusolver",
    "nvidia-cusparse",
    "nvidia-cusparselt-cu13",
    "nvidia-nccl-cu13",
    "nvidia-nvjitlink",
    "nvidia-nvshmem-cu13",
    "nvidia-nvtx",
    "triton",
]

GPU_FOLDERS = [
    "nvidia",
    "triton",
    "cuda",
    "cuda_bindings",
    "cuda_pathfinder",
]

PROVIDER_MODULES_DIR = Path("src") / "toolkit_modules"
PROVIDER_MANIFEST_PATH = PROVIDER_MODULES_DIR / "manifest.py"
PROVIDER_SKIP_FILES = {"__init__.py", "base.py", "loader.py", "manifest.py"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cross-platform PyInstaller build runner for FamilyCo CLI."
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable used to create build venv (default: current Python).",
    )
    parser.add_argument(
        "--venv-dir",
        default=".venv-build",
        help="Build virtual environment directory.",
    )
    parser.add_argument(
        "--spec",
        default=DEFAULT_SPEC,
        help="PyInstaller spec file path.",
    )
    parser.add_argument(
        "--requirements",
        default=DEFAULT_REQUIREMENTS,
        help="Requirements file used for build environment.",
    )
    parser.add_argument(
        "--dist-dir",
        default="dist",
        help="PyInstaller dist output directory.",
    )
    parser.add_argument(
        "--work-dir",
        default="build",
        help="PyInstaller work output directory.",
    )
    parser.add_argument(
        "--extra-index-url",
        default=CPU_INDEX_URL,
        help="Extra package index URL for dependency installation.",
    )
    parser.add_argument(
        "--keep-venv",
        action="store_true",
        help="Reuse existing build venv instead of recreating.",
    )
    parser.add_argument(
        "--skip-gpu-prune",
        action="store_true",
        help="Skip uninstalling/removing GPU-related packages.",
    )
    parser.add_argument(
        "--skip-smoke-test",
        action="store_true",
        help="Skip post-build smoke tests on generated executable.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned steps without executing commands.",
    )
    return parser.parse_args()


def _venv_python_path(venv_dir: Path) -> Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _fmt_command(command: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in command)


def _run(
    command: list[str],
    *,
    cwd: Path,
    dry_run: bool,
    check: bool = True,
) -> subprocess.CompletedProcess[str] | None:
    print(f"$ {_fmt_command(command)}")
    if dry_run:
        return None

    return subprocess.run(
        command,
        cwd=str(cwd),
        check=check,
        text=True,
    )


def _cleanup_gpu_folders(python_executable: Path, root_dir: Path, dry_run: bool) -> None:
    cleanup_code = (
        "from pathlib import Path\n"
        "import shutil\n"
        "import site\n"
        f"targets = {GPU_FOLDERS!r}\n"
        "removed = []\n"
        "for base in [Path(p) for p in site.getsitepackages()]:\n"
        "    for name in targets:\n"
        "        candidate = base / name\n"
        "        if candidate.exists():\n"
        "            shutil.rmtree(candidate, ignore_errors=True)\n"
        "            removed.append(str(candidate))\n"
        "for item in removed:\n"
        "    print(item)\n"
    )
    _run(
        [str(python_executable), "-c", cleanup_code],
        cwd=root_dir,
        dry_run=dry_run,
    )


def _binary_path(dist_dir: Path) -> Path:
    suffix = ".exe" if os.name == "nt" else ""
    return dist_dir / f"{BINARY_NAME}{suffix}"


def _sync_provider_manifest(root_dir: Path) -> None:
    providers_dir = root_dir / PROVIDER_MODULES_DIR
    if not providers_dir.exists():
        raise RuntimeError(f"Provider directory not found: {providers_dir}")

    provider_module_names: list[str] = []
    for file_path in sorted(providers_dir.glob("*.py")):
        if file_path.name in PROVIDER_SKIP_FILES:
            continue
        if file_path.stem.startswith("_"):
            continue
        provider_module_names.append(f"toolkit_modules.{file_path.stem}")

    if not provider_module_names:
        raise RuntimeError("No toolkit module providers found under src/toolkit_modules")

    manifest_content = [
        "from __future__ import annotations",
        "",
        "# Auto-generated by scripts/build.py before packaging.",
        "PROVIDER_MODULES = (",
    ]
    for module_name in provider_module_names:
        manifest_content.append(f'    "{module_name}",')
    manifest_content.append(")")
    manifest_content.append("")

    manifest_path = root_dir / PROVIDER_MANIFEST_PATH
    manifest_path.write_text("\n".join(manifest_content), encoding="utf-8")


def _smoke_test(binary_path: Path, root_dir: Path, dry_run: bool) -> None:
    readme_path = root_dir / "README.md"
    _run([str(binary_path), "--help"], cwd=root_dir, dry_run=dry_run)
    _run(
        [
            str(binary_path),
            "doc-convert",
            str(readme_path),
            "--dry-run",
        ],
        cwd=root_dir,
        dry_run=dry_run,
    )


def main() -> int:
    args = parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    python_cmd = Path(args.python).expanduser()
    venv_dir = (root_dir / args.venv_dir).resolve()
    spec_path = (root_dir / args.spec).resolve()
    requirements_path = (root_dir / args.requirements).resolve()
    dist_dir = (root_dir / args.dist_dir).resolve()
    work_dir = (root_dir / args.work_dir).resolve()

    if not spec_path.exists():
        print(f"Spec file not found: {spec_path}", file=sys.stderr)
        return 2
    if not requirements_path.exists():
        print(f"Requirements file not found: {requirements_path}", file=sys.stderr)
        return 2

    _sync_provider_manifest(root_dir)

    print("[1/6] Preparing build virtual environment")
    if venv_dir.exists() and not args.keep_venv:
        if args.dry_run:
            print(f"Would remove existing venv: {venv_dir}")
        else:
            shutil.rmtree(venv_dir)
    if not venv_dir.exists():
        _run(
            [str(python_cmd), "-m", "venv", str(venv_dir)],
            cwd=root_dir,
            dry_run=args.dry_run,
        )

    venv_python = _venv_python_path(venv_dir)

    print("[2/6] Installing build tooling")
    _run(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--upgrade",
            "pip",
            "setuptools<82",
            "wheel",
        ],
        cwd=root_dir,
        dry_run=args.dry_run,
    )
    _run(
        [str(venv_python), "-m", "pip", "install", "pyinstaller"],
        cwd=root_dir,
        dry_run=args.dry_run,
    )

    print("[3/6] Installing project dependencies")
    _run(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "-r",
            str(requirements_path),
            "--extra-index-url",
            args.extra_index_url,
        ],
        cwd=root_dir,
        dry_run=args.dry_run,
    )

    print("[4/6] Pruning GPU-only dependencies")
    if args.skip_gpu_prune:
        print("Skipping GPU package pruning by request.")
    else:
        _run(
            [str(venv_python), "-m", "pip", "uninstall", "-y", *GPU_PACKAGES],
            cwd=root_dir,
            dry_run=args.dry_run,
            check=False,
        )
        _cleanup_gpu_folders(
            python_executable=venv_python,
            root_dir=root_dir,
            dry_run=args.dry_run,
        )

    print("[5/6] Running PyInstaller build")
    pyinstaller_cmd = [
        str(venv_python),
        "-m",
        "PyInstaller",
        "--clean",
        "--noconfirm",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        str(spec_path),
    ]
    _run(pyinstaller_cmd, cwd=root_dir, dry_run=args.dry_run)

    print("[6/6] Running smoke tests")
    binary_path = _binary_path(dist_dir)
    if args.skip_smoke_test:
        print("Skipping smoke test by request.")
    else:
        if not args.dry_run and not binary_path.exists():
            print(f"Built binary not found: {binary_path}", file=sys.stderr)
            return 2
        _smoke_test(binary_path=binary_path, root_dir=root_dir, dry_run=args.dry_run)

    print("Build workflow completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
