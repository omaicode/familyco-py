from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .commands import get_registered_commands
from .commands.base import Command

DEFAULT_COMMAND = "convert"


def _build_legacy_parser(default_command: Command) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-convert",
        description="Convert documents to Markdown/JSON/HTML using Docling + RapidOCR.",
    )
    default_command.configure_parser(parser)
    parser.set_defaults(
        _command_handler=default_command.run,
        _command_name=default_command.name,
    )
    return parser


def _build_subcommand_parser(commands: dict[str, Command]) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-convert",
        description="Document toolkit CLI for conversion and future utilities.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command in commands.values():
        subparser = subparsers.add_parser(
            command.name,
            help=command.help_text,
            description=command.help_text,
        )
        command.configure_parser(subparser)
        subparser.set_defaults(_command_handler=command.run, _command_name=command.name)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    incoming = list(argv) if argv is not None else sys.argv[1:]
    commands = get_registered_commands()

    default_command = commands[DEFAULT_COMMAND]
    if incoming and incoming[0] in commands:
        parser = _build_subcommand_parser(commands)
    else:
        parser = _build_legacy_parser(default_command)

    args = parser.parse_args(incoming)
    handler = getattr(args, "_command_handler", None)
    if handler is None:
        parser.print_help(sys.stderr)
        return 2

    return int(handler(args))
