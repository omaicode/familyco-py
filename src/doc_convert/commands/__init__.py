from __future__ import annotations

from .base import Command
from .convert import build_command as build_convert_command


def get_registered_commands() -> dict[str, Command]:
    command = build_convert_command()
    return {command.name: command}
