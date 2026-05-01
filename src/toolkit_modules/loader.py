from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType

from .base import CliModule

PROVIDER_FUNCTION = "get_module"


def _iter_provider_module_names() -> list[str]:
    package_name = __name__.rsplit(".", maxsplit=1)[0]
    package = importlib.import_module(package_name)
    names: list[str] = []

    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name.startswith("_"):
            continue
        if module_info.name in {"base", "loader", "manifest"}:
            continue
        names.append(f"{package_name}.{module_info.name}")

    if names:
        return sorted(names)

    # In PyInstaller frozen mode, pkgutil iteration can return no submodules.
    try:
        from .manifest import PROVIDER_MODULES
    except ImportError:
        return []

    return sorted(set(PROVIDER_MODULES))


def _load_provider(module_name: str) -> CliModule:
    imported: ModuleType = importlib.import_module(module_name)
    factory = getattr(imported, PROVIDER_FUNCTION, None)
    if not callable(factory):
        raise RuntimeError(
            f"Invalid module provider '{module_name}': missing callable {PROVIDER_FUNCTION}()."
        )

    loaded = factory()
    if not isinstance(loaded, CliModule):
        raise RuntimeError(
            f"Invalid module provider '{module_name}': {PROVIDER_FUNCTION}() must return CliModule."
        )

    return loaded


def discover_modules() -> dict[str, CliModule]:
    modules: dict[str, CliModule] = {}
    for module_name in _iter_provider_module_names():
        loaded = _load_provider(module_name)
        if loaded.name in modules:
            raise RuntimeError(f"Duplicate module name detected: {loaded.name}")
        modules[loaded.name] = loaded

    return modules
