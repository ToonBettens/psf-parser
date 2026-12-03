"""The `psf-parser` command: print what a raw folder or a single PSF file holds."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from psf_parser.database import LOGFILE, Database
from psf_parser.errors import PsfParserError
from psf_parser.model import File


def main(argv: Sequence[str] | None = None) -> int:
    """Print the listing of a raw folder, or the run and variables of one file.

    Args:
        argv: The arguments after the program name, or None to read them from the command line.

    Returns:
        The exit status: 0, or 1 when the path can't be read.
    """
    parser = argparse.ArgumentParser(
        prog="psf-parser",
        description="Print what a Spectre raw folder or a single PSF file holds.",
    )
    parser.add_argument("path", type=Path, help="a raw folder with a logFile, or one PSF file")
    path = parser.parse_args(argv).path
    if path.is_dir() and not (path / LOGFILE).is_file():
        print(f"psf-parser: {path} has no {LOGFILE}; pass a single file instead", file=sys.stderr)
        return 1
    try:
        text = str(Database(path) if path.is_dir() else File(path))
    except (OSError, PsfParserError) as error:
        print(f"psf-parser: {error}", file=sys.stderr)
        return 1
    try:
        print(text)
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader stopped early, as `head` does. Python would report the closed pipe at exit.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 0
