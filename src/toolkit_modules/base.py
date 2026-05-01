from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

Runner = Callable[[Sequence[str] | None], int]


@dataclass(frozen=True)
class CliModule:
    name: str
    description: str
    run: Runner
