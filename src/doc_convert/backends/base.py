from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class BackendError:
    component: str
    message: str


@dataclass
class BackendConversionResult:
    status: str
    document: Any | None = None
    errors: list[BackendError] = field(default_factory=list)


class ConverterBackend(Protocol):
    def convert(self, file_path: Path, page_range: tuple[int, int]) -> BackendConversionResult:
        ...
