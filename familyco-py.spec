# -*- mode: python ; coding: utf-8 -*-

import importlib.util
import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)

ROOT_DIR = Path.cwd().resolve()
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def module_exists(module_name):
    return importlib.util.find_spec(module_name) is not None


def safe_collect_all(module_name):
    if not module_exists(module_name):
        return [], [], []
    return collect_all(module_name)


def safe_collect_data_files(module_name):
    if not module_exists(module_name):
        return []
    return collect_data_files(module_name)


def safe_collect_dynamic_libs(module_name):
    if not module_exists(module_name):
        return []
    return collect_dynamic_libs(module_name)


def safe_collect_submodules(module_name):
    if not module_exists(module_name):
        return []
    return collect_submodules(module_name)


def safe_copy_metadata(distribution_name):
    try:
        return copy_metadata(distribution_name)
    except Exception:
        return []


datas = []
binaries = []
hidden_imports = ["torch", "numpy", "docling.models.plugins.defaults"]
hidden_imports += safe_collect_submodules("toolkit_modules")

docling_datas, docling_binaries, docling_hiddenimports = safe_collect_all("docling")
datas += docling_datas
binaries += docling_binaries
hidden_imports += docling_hiddenimports

for rapidocr_module in ("rapidocr", "rapidocr_onnxruntime"):
    rapidocr_datas, rapidocr_binaries, rapidocr_hiddenimports = safe_collect_all(
        rapidocr_module
    )
    datas += rapidocr_datas
    binaries += rapidocr_binaries
    hidden_imports += rapidocr_hiddenimports

datas += safe_collect_data_files("docling")
datas += safe_collect_data_files("docling_core")
datas += safe_collect_data_files("rapidocr")
datas += safe_collect_data_files("rapidocr_onnxruntime")

if module_exists("docling_parse"):
    import docling_parse

    docling_parse_path = Path(docling_parse.__file__).resolve().parent
    pdf_resources = docling_parse_path / "pdf_resources"
    if pdf_resources.exists():
        datas += [(str(pdf_resources), "docling_parse/pdf_resources")]

for distribution in (
    "docling",
    "docling-core",
    "rapidocr",
    "rapidocr-onnxruntime",
    "onnxruntime",
    "torch",
    "numpy",
    "tqdm",
    "regex",
    "requests",
    "packaging",
    "filelock",
    "typing-extensions",
    "typing_extensions",
):
    datas += safe_copy_metadata(distribution)

binaries += safe_collect_dynamic_libs("onnxruntime")
binaries += safe_collect_dynamic_libs("pypdfium2_raw")

# Deduplicate while preserving order for deterministic builds.
datas = list(dict.fromkeys(datas))
binaries = list(dict.fromkeys(binaries))
hidden_imports = list(dict.fromkeys(hidden_imports))

block_cipher = None

a = Analysis(
    ["src/main.py"],
    pathex=["src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
    module_collection_mode={
        "docling": "pyz+py",
        "docling_core": "pyz+py",
    },
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="familyco-py",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)