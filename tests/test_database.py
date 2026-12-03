"""A raw folder opens as a Database: its analyses, their netlist paths, and what the logFile says about them."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from tests.conftest import RUNS_DIR

import psf_parser
from psf_parser import database

# The path of every analysis in the corpus, in logFile order. A change to the naming rules shows here
# as a diff. Entry names stand in where no netlist path can be derived (format-notes 4.4).
EXPECTED_PATHS = {
    "default_precision@25.1": ["myop", "mydc", "myac", "mytran"],
    "device_match@25.1": [
        "myop",
        "myop.sens",
        "myac",
        "myac.sens",
        "mymatch",
        "mytemp_myswept-sweep",
        "mytemp-000_myswept-dcmatch",
        "mytemp-001_myswept-dcmatch",
        "mytemp-002_myswept-dcmatch",
    ],
    "long_tran@21.1": ["mytran"],
    "long_tran@25.1": ["mytran"],
    "rc_lowpass@23.1": [
        "myinfo_Oppoint",
        "myinfo_Models",
        "myinfo_all",
        "myop",
        "mydc",
        "myac",
        "mytran",
        "mysweep/dc1",
        "mysweep/ac1",
        "mysweep/mynestedsweep/ac2",
        "mymonte/dc2",
        "mymonte/tran1",
    ],
    "rf_periodic@25.1": [
        "mypss.td",
        "mypss.fd",
        "mypac",
        "mypxf",
        "mypnoise",
        "mypsp",
        "mypstb",
        "mypstb.margin",
        "mysweep/pss2.td",
        "mysweep/pss2.fd",
        "mysweep/pac2",
    ],
    "rf_quasi@25.1": [
        "myqpss.fi",
        "myqpss.fd",
        "myqpac",
        "myqpnoise",
        "myhb.fd",
        "myhb.fi",
        "myhbac",
        "myenv.fd",
        "myenv.td",
    ],
    "small_signal@25.1": [
        "mynoise",
        "myxf",
        "mypz",
        "mysp",
        "myspnoise.noise",
        "myspnoise",
        "mystb",
        "mystb.margin",
    ],
    "sweeps@25.1": ["mypairs/ac1", "mytemp/dc1", "mytemp/tr1", "mymonte/myinner/dc2", "before", "after"],
    "types@25.1": ["pars", "allp.info", "insts", "subs.info", "prims.info", "every", "myop"],
}
# Spectre 21.1 and 23.1 name their entries as 25.1 does.
EXPECTED_PATHS["rc_lowpass@25.1"] = EXPECTED_PATHS["rc_lowpass@23.1"]
for _name in ("long_tran", "rf_quasi", "sweeps", "types"):
    EXPECTED_PATHS[f"{_name}@21.1"] = EXPECTED_PATHS[f"{_name}@25.1"]


def _folders() -> list[Path]:
    return sorted(folder for run in RUNS_DIR.iterdir() for folder in run.iterdir() if folder.is_dir())


def _copy(tmp_path: Path, run: str, fmt: str = "ascii") -> Path:
    return Path(shutil.copytree(RUNS_DIR / run / fmt, tmp_path / run))


def _edit_logfile(folder: Path, old: str, new: str, count: int = -1) -> None:
    logfile = folder / "logFile"
    text = logfile.read_text()
    assert old in text
    logfile.write_text(text.replace(old, new, count))


def test_every_run_has_expected_paths():
    assert sorted(EXPECTED_PATHS) == sorted(run.name for run in RUNS_DIR.iterdir() if run.is_dir())


@pytest.mark.parametrize("folder", _folders(), ids=lambda folder: f"{folder.parent.name}/{folder.name}")
def test_paths_of_every_analysis(folder):
    db = psf_parser.Database(folder)
    assert list(db.analyses) == EXPECTED_PATHS[folder.parent.name]
    for path, analysis in db.analyses.items():
        assert analysis.path == path
        assert analysis.has_path == (path != analysis.entry)
        assert db[path] is analysis
        assert db.entry(analysis.entry) is analysis
        assert analysis.missing == ()


def test_unlinked_dcmatch_keeps_entry_names():
    db = psf_parser.Database(RUNS_DIR / "device_match@25.1" / "ascii")
    unlinked = db["mytemp-000_myswept-dcmatch"]
    assert not unlinked.has_path
    assert unlinked.entry == "mytemp-000_myswept-dcmatch"


def test_nested_sweep_names_its_root_and_levels():
    db = psf_parser.Database(RUNS_DIR / "rc_lowpass@25.1" / "binary")
    analysis = db["mysweep/mynestedsweep/ac2"]
    assert analysis.entry == "mysweep_ac2-sweep"
    assert [level.name for level in analysis._levels] == ["R1:r", "C1:c"]
    assert [level.counts for level in analysis._levels] == [(3,), (3, 3, 3)]


def test_paramset_level_is_named_after_its_statement():
    db = psf_parser.Database(RUNS_DIR / "sweeps@21.1" / "ascii")
    (level,) = db["mypairs/ac1"]._levels
    assert level.name == "mypairs"
    assert level.parameters == ("rval", "cval")


def test_listing_shows_the_run_then_paths_axes_and_sizes():
    listing = str(psf_parser.Database(RUNS_DIR / "rc_lowpass@25.1" / "ascii")).splitlines()
    assert listing[0].endswith("rc_lowpass@25.1/ascii")
    assert listing[1:4] == ["  RC Low-Pass Filter", "  Spectre 25.1.0.181.isr3, Thu Nov 19 18:29:25 2026", ""]
    assert listing[4].startswith("12 analyses:")
    assert listing[5].split()[:1] == ["myinfo_Oppoint"]
    assert listing[14].split()[:-2] == ["mysweep/mynestedsweep/ac2", "R1:r", "(3),", "C1:c", "(3),", "freq"]
    # The total on the count line ends where the size column ends.
    assert {len(line) for line in listing[4:]} == {len(listing[4])}


def test_listing_sizes_count_every_file_of_a_tree_and_add_up():
    folder = RUNS_DIR / "rc_lowpass@25.1" / "binary"
    db = psf_parser.Database(folder)
    files = [*folder.glob("mysweep-*_mynestedsweep-*_ac2.ac"), *folder.glob("mysweep-*_mynestedsweep_ac2.sweep")]
    files.append(folder / "mysweep_ac2.sweep")
    assert len(files) == 13
    assert db["mysweep/mynestedsweep/ac2"]._size == sum(file.stat().st_size for file in files)
    listing = str(db).splitlines()
    total = sum(analysis._size for analysis in db.analyses.values())
    assert listing[4].endswith(f"{total / 1000:.1f} kB")


@pytest.mark.parametrize(
    ("size", "shown"),
    [(0, "0 B"), (999, "999 B"), (1000, "1.0 kB"), (113588, "113.6 kB"), (999949, "999.9 kB"), (999950, "1.0 MB")],
)
def test_sizes_are_shown_in_decimal_units(size, shown):
    assert database._format_size(size) == shown


def test_header_is_the_logfile_header():
    folder = RUNS_DIR / "sweeps@21.1" / "ascii"
    db = psf_parser.Database(folder)
    assert dict(db.header) == psf_parser.File(folder / "logFile").header
    assert db.header["version"] == "21.1.0.132.isr1"


def test_listing_leaves_out_what_the_header_lacks(tmp_path):
    folder = _copy(tmp_path, "default_precision@25.1")
    _edit_logfile(folder, '"design" "//', '"designed" "//')
    _edit_logfile(folder, '"version" "25.1', '"versioned" "25.1')
    listing = str(psf_parser.Database(folder)).splitlines()
    assert listing[1:3] == ["  Thu Nov 19 18:29:23 2026", ""]
    assert listing[3].split()[:2] == ["4", "analyses:"]


def test_listing_marks_entry_names():
    listing = str(psf_parser.Database(RUNS_DIR / "device_match@25.1" / "ascii"))
    assert "mytemp-000_myswept-dcmatch   (entry name, no netlist path)" in listing


def test_shared_path_falls_back_to_entry_names(tmp_path):
    folder = _copy(tmp_path, "default_precision@25.1")
    _edit_logfile(folder, '"myac-ac"', '"myop-ac"')
    db = psf_parser.Database(folder)
    assert list(db.analyses) == ["myop-dc", "mydc", "myop-ac", "mytran"]
    assert not db.entry("myop-dc").has_path


def test_entry_with_missing_parent_is_its_own_analysis(tmp_path):
    folder = _copy(tmp_path, "sweeps@25.1")
    _edit_logfile(folder, '"PSF"\n"mypairs_ac1-sweep"', '"PSF"\n"gone-sweep"', count=1)
    db = psf_parser.Database(folder)
    assert db["mypairs/ac1"]._levels[0].counts == (2,)
    assert not db.entry("mypairs-000_ac1-ac").has_path


def test_missing_lists_deleted_leaf_files(tmp_path):
    folder = _copy(tmp_path, "rc_lowpass@25.1", "binary")
    gone = folder / "mysweep-001_mynestedsweep-002_ac2.ac"
    gone.unlink()
    db = psf_parser.Database(folder)
    assert db["mysweep/mynestedsweep/ac2"].missing == (gone,)
    assert db["mysweep/ac1"].missing == ()


def test_a_run_whose_file_is_missing_raises_file_not_found(tmp_path):
    folder = _copy(tmp_path, "rc_lowpass@25.1", "binary")
    (folder / "mymonte-003_tran1.tran.tran").unlink()
    out = psf_parser.Database(folder)["mymonte/tran1"]["out"]
    with pytest.raises(
        FileNotFoundError, match=r"^'out' in 'mymonte/tran1': mymonte-003_tran1\.tran\.tran is missing$"
    ):
        _ = out[2].values
    assert len(out[0].values) == 62
    with pytest.raises(ValueError, match=r"mymonte-003_tran1\.tran\.tran is missing"):
        _ = out.values


def test_outer_point_with_every_file_missing_raises_file_not_found(tmp_path):
    folder = _copy(tmp_path, "rc_lowpass@25.1", "binary")
    for file in folder.glob("mysweep-002_mynestedsweep-*_ac2.ac"):
        file.unlink()
    out = psf_parser.Database(folder)["mysweep/mynestedsweep/ac2"]["out"]
    with pytest.raises(FileNotFoundError, match=r"-000_ac2\.ac, \S+-001_ac2\.ac, \S+-002_ac2\.ac are missing$"):
        _ = out[2].values
    assert out[1].values.shape == (3, 61)


def test_listing_counts_missing_files(tmp_path):
    folder = _copy(tmp_path, "rc_lowpass@25.1", "binary")
    for name in ("mymonte-003_tran1.tran.tran", "mysweep-000_ac1.ac", "mysweep-001_ac1.ac"):
        (folder / name).unlink()
    lines = {line.split()[0]: line for line in str(psf_parser.Database(folder)).splitlines()[5:]}
    assert "iteration (3), time (1 file missing)" in lines["mymonte/tran1"]
    assert "R1:r (3), freq (2 files missing)" in lines["mysweep/ac1"]
    assert "missing" not in lines["mysweep/dc1"]


def test_folder_without_logfile_points_to_file(tmp_path):
    with pytest.raises(FileNotFoundError, match=r"psf_parser\.File"):
        psf_parser.Database(tmp_path)


def test_logfile_entries_need_analysis_fields(tmp_path):
    # An operating point is a PSF file of named entries, but not a logFile.
    shutil.copy(RUNS_DIR / "default_precision@25.1" / "ascii" / "myop.dc", tmp_path / "logFile")
    with pytest.raises(psf_parser.PsfParseError, match="lacks the fields"):
        psf_parser.Database(tmp_path)


def test_entry_inside_a_tree_names_its_analysis():
    db = psf_parser.Database(RUNS_DIR / "rc_lowpass@25.1" / "ascii")
    with pytest.raises(KeyError, match=r"inside the analysis 'mysweep/mynestedsweep/ac2'"):
        db.entry("mysweep-001_mynestedsweep-002_ac2-ac")
    with pytest.raises(KeyError, match="no logFile entry"):
        db.entry("nothing")


def test_entry_name_given_as_path_suggests_entry():
    db = psf_parser.Database(RUNS_DIR / "rc_lowpass@25.1" / "ascii")
    with pytest.raises(KeyError, match=r"use db\.entry\(\)"):
        _ = db["mysweep_ac2-sweep"]
