"""The `psf-parser` command prints a folder's listing or a file's run and variables."""

from __future__ import annotations

import subprocess
import sys

from tests.conftest import RUNS_DIR

import psf_parser
from psf_parser._cli import main

FOLDER = RUNS_DIR / "rc_lowpass@25.1" / "binary"


def test_folder_prints_the_database_listing(capsys):
    assert main([str(FOLDER)]) == 0
    assert capsys.readouterr().out == str(psf_parser.Database(FOLDER)) + "\n"


def test_file_prints_its_run_and_variables(capsys):
    assert main([str(FOLDER / "myac.ac")]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == [
        "  RC Low-Pass Filter",
        "  Spectre 25.1.0.181.isr3, AC Analysis `myac': freq = (1 Hz -> 1 MHz)",
        "",
        "4 variables:",
        "  freq    Hz   float64   sweep",
        "  in      V    complex",
        "  out     V    complex",
        "  Vin:p   A    complex",
    ]


def test_ascii_and_binary_files_print_alike():
    ascii_file = psf_parser.File(RUNS_DIR / "rc_lowpass@25.1" / "ascii" / "myop.dc")
    binary_file = psf_parser.File(FOLDER / "myop.dc")
    assert str(ascii_file).splitlines()[1:] == str(binary_file).splitlines()[1:]


def test_unreadable_path_exits_with_one(tmp_path, capsys):
    assert main([str(tmp_path / "nothing")]) == 1
    assert capsys.readouterr().err.startswith("psf-parser: ")
    assert main([str(tmp_path)]) == 1  # a folder without a logFile
    assert "has no logFile; pass a single file instead" in capsys.readouterr().err


def test_runs_as_a_module():
    result = subprocess.run(
        [sys.executable, "-m", "psf_parser", str(FOLDER / "myac.ac")], capture_output=True, text=True, check=True
    )
    assert result.stdout.startswith("File ")
