"""The examples in the docs run on the RC low-pass test data, and print what the docs say they print."""

from __future__ import annotations

import contextlib
import io
import re
import shutil
from pathlib import Path

import pytest
from tests.conftest import RUNS_DIR

ROOT = Path(__file__).parents[1]
# The README names its analysis more simply than the test data does.
RENAMED = {"README.md": {'"mysweep/myac"': '"mysweep/ac1"'}}
# The guide shows a sample title and start time in its listing, written into the logFile of its copy.
GUIDE_HEADER = {"design": "// RC low-pass filter", "Log Time Stamp": "Mon Jan 12 09:30:00 2026"}
BLOCK = re.compile(r"^```python\n(.*?)^```\n(?:\n```text\n(.*?)^```\n)?", re.MULTILINE | re.DOTALL)


@pytest.mark.parametrize(("path", "folder"), [("README.md", "raw"), ("docs/guide.md", "rc_lowpass.raw")])
def test_examples(path, folder, tmp_path, monkeypatch):
    # Python blocks share one namespace per file, and a `text` block right after one is its output.
    shutil.copytree(RUNS_DIR / "rc_lowpass@25.1" / "binary", tmp_path / folder)
    if path == "docs/guide.md":
        _set_header(tmp_path / folder / "logFile", GUIDE_HEADER)
        # The section on missing files opens a copy whose Monte Carlo stopped before its third run.
        stopped = Path(shutil.copytree(tmp_path / folder, tmp_path / "stopped.raw"))
        (stopped / "mymonte-003_tran1.tran.tran").unlink()
    monkeypatch.chdir(tmp_path)
    file = ROOT / path
    source = file.read_text()
    for name, name_in_data in RENAMED.get(path, {}).items():
        assert name in source
        source = source.replace(name, name_in_data)
    namespace: dict = {"__name__": "__main__"}
    blocks = list(BLOCK.finditer(source))
    assert blocks
    for block in blocks:
        padding = "\n" * source.count("\n", 0, block.start(1))  # So that errors point at the line in the file.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(compile(padding + block[1], str(file), "exec"), namespace)
        if block[2] is not None:
            assert out.getvalue().strip() == block[2].strip()


def _set_header(logfile: Path, values: dict[str, str]) -> None:
    text = logfile.read_text()
    for key, value in values.items():
        line = re.search(rf'^"{re.escape(key)}" ".*"$', text, re.MULTILINE)
        assert line is not None, key
        text = text.replace(line[0], f'"{key}" "{value}"')
    logfile.write_text(text)


def test_guide_shows_the_netlist_of_its_test_data():
    # The guide's netlist is the test netlist under the sample title, without its header comment.
    netlist = (ROOT / "tests" / "netlists" / "base" / "rc_lowpass.scs").read_text().splitlines()
    while netlist and (netlist[0].startswith("//") or not netlist[0].strip()):
        netlist.pop(0)
    guide = (ROOT / "docs" / "guide.md").read_text()
    shown = re.search(r"^```text\n(// .*?\n\nsimulator lang=spectre\n.*?)^```\n", guide, re.MULTILINE | re.DOTALL)
    assert shown is not None
    assert shown[1].splitlines() == [GUIDE_HEADER["design"], "", *netlist]
