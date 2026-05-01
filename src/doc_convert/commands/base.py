from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Callable

ParserBuilder = Callable[[argparse.ArgumentParser], None]
CommandHandler = Callable[[argparse.Namespace], int]


@dataclass(frozen=True)
class Command:
    name: str
    help_text: str
    configure_parser: ParserBuilder
    run: CommandHandler
