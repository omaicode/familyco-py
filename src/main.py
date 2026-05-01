from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

from toolkit_modules import CliModule, discover_modules


DEFAULT_MODULE = "doc-convert"


def _looks_like_module_name(value: str) -> bool:
    if not value or value.startswith("-"):
        return False
    normalized = value.lower()
    allowed = set("abcdefghijklmnopqrstuvwxyz0123456789-")
    return all(char in allowed for char in normalized) and any(
        char.isalpha() for char in normalized
    )


def _print_help(modules: dict[str, CliModule]) -> None:
    print("FamilyCo Python Toolkit CLI")
    print()
    print("Usage:")
    print("  familyco-py <module> [module args]")
    print()
    print("Available modules:")
    for module in modules.values():
        print(f"  {module.name:<14} {module.description}")
    print()
    print("Compatibility mode:")
    print("  familyco-py <doc-convert args>")
    print("  This automatically routes to module 'doc-convert'.")


def main(argv: Sequence[str] | None = None) -> int:
    incoming = list(argv) if argv is not None else sys.argv[1:]

    try:
        modules = discover_modules()
    except RuntimeError as error:
        print(f"Module registry error: {error}", file=sys.stderr)
        return 2

    if not modules:
        print("No CLI modules registered. Add providers under src/toolkit_modules.", file=sys.stderr)
        return 2
    if DEFAULT_MODULE not in modules:
        print(
            f"Default module '{DEFAULT_MODULE}' is not registered.",
            file=sys.stderr,
        )
        return 2

    if not incoming or incoming[0] in {"-h", "--help", "help", "--list-modules"}:
        _print_help(modules)
        return 0

    first_arg = incoming[0]
    module = modules.get(first_arg)
    if module is not None:
        return module.run(incoming[1:])

    if _looks_like_module_name(first_arg) and not Path(first_arg).exists():
        print(f"Unknown module: {first_arg}", file=sys.stderr)
        print("Use --help to see available modules.", file=sys.stderr)
        return 2

    return modules[DEFAULT_MODULE].run(incoming)


if __name__ == "__main__":
    raise SystemExit(main())
