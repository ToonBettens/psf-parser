# Guide

An introduction to psf-parser, by example.

The examples use the output of an RC low-pass filter. Its netlist has an
operating point, a dc sweep, an ac and a transient analysis, a nested sweep of
`R1:r` and `C1:c`, a Monte Carlo run, and three `info` statements:

```text
// RC low-pass filter

simulator lang=spectre
global 0

parameters rval=1k cval=1u  // tau = R*C = 1ms

Vin (in  0)   vsource dc=1 mag=1 type=pulse val0=0 val1=1 delay=1m rise=1u fall=1u width=50m period=100m
R1  (in  out) resistor r=rval
C1  (out 0)   capacitor c=cval

// --- Deliberately fix the precision --- //
psfopts options precision="%.17g"

// --- info statements ---
myinfo_Oppoint info what=oppoint where=rawfile
myinfo_Models  info what=models  where=rawfile
myinfo_all     info what=all     where=rawfile

// --- scalar values ---
myop dc

// --- swept scalars ---
mydc dc dev=Vin param=dc start=0 stop=2
myac ac start=1 stop=1M dec=10
mytran tran stop=500m maxstep=1m

// --- sweep parents and nested sweeps ---
mysweep sweep dev=R1 param=r values=[1k 2k 3k] {
    dc1 dc dev=Vin param=dc start=0 stop=2
    ac1 ac start=1 stop=1M dec=10
    mynestedsweep sweep dev=C1 param=c values=[1u 2u 3u] {
        ac2 ac start=1 stop=1M dec=10
    }
}

// --- Monte Carlo: iteration-swept parent with per-run children ---
statistics {
    process {
        vary rval dist=gauss std=10 percent=yes
    }
}

mymonte montecarlo numruns=3 seed=1 variations=process donominal=no savefamilyplots=yes {
    dc2   dc   dev=Vin param=dc start=0 stop=2
    tran1 tran stop=5m
}
```

## Running Spectre

psf-parser reads psfbin and psfascii, but not psfxl, which Spectre writes by
default for some analyses. So pass the format explicitly. Spectre writes the
results into the folder `rc_lowpass.raw`:

```text
spectre rc_lowpass.scs -format psfbin
```

## Opening a raw folder

A raw folder opens as a `Database`. Opening it reads only the `logFile`, which
lists every result and how they nest. Printing it lists every analysis with its
axes and the size of its files on disk:

```python
import psf_parser as psf

db = psf.Database("./rc_lowpass.raw")
print(db)
```

```text
Database rc_lowpass.raw
  RC low-pass filter
  Spectre 25.1.0.181.isr3, Mon Jan 12 09:30:00 2026

12 analyses:                                             375.6 kB
  myinfo_Oppoint                                           2.8 kB
  myinfo_Models                                            1.0 kB
  myinfo_all                                              28.4 kB
  myop                                                     2.8 kB
  mydc                        dc                           6.3 kB
  myac                        freq                         8.3 kB
  mytran                      time                        53.3 kB
  mysweep/dc1                 R1:r (3), dc                22.0 kB
  mysweep/ac1                 R1:r (3), freq              27.9 kB
  mysweep/mynestedsweep/ac2   R1:r (3), C1:c (3), freq    87.2 kB
  mymonte/dc2                 iteration (3), dc           22.1 kB
  mymonte/tran1               iteration (3), time        113.6 kB
```

From a terminal, `psf-parser ./rc_lowpass.raw` prints the same listing.

An analysis is found by its netlist path: the statement names from the outside
in, separated by `/`. Where one statement writes several results, the kind
follows a dot, as in `mypss.td` and `mypss.fd` for a pss, or `mystb.margin`
for the margins of an stb.

Spectre's own name for a result is its logFile entry name, and `db.entry()`
takes that name instead. The few results whose netlist path can't be worked out
safely keep their entry name as their path, and the listing says so.

```python
ac2 = db["mysweep/mynestedsweep/ac2"]
print(ac2.entry)
print(db.entry("mysweep_ac2-sweep") is ac2)
```

```text
mysweep_ac2-sweep
True
```

## Signals

Each quantity of an analysis is a `Signal`. A Signal spans every file of its
analysis, so the nested sweep's `out` is one array over the two sweeps and the
frequency, read from nine files when its values are first asked for:

```python
print(list(ac2.signals))

out = ac2["out"]
print(out)
print(out.values.shape)
```

```text
['in', 'out', 'Vin:p']
<Signal out [V]: R1:r, C1:c, freq>
(3, 3, 61)
```

Its axes are in the same order as the array's dimensions, from the outside in:

```python
for axis in out.axes:
    print(axis.name, axis.units, axis.values[:3])
```

```text
R1:r Ohm [1000. 2000. 3000.]
C1:c F [1.e-06 2.e-06 3.e-06]
freq Hz [1.         1.25892541 1.58489319]
```

Values are read-only numpy arrays. `.copy()` gives one to write to.

## Indexing and selection

Indexing a Signal by position goes into its axes from the outside in, and gives
a smaller Signal with the axes that remain:

```python
print(out[1])
print(out[1, 2].values.shape)
```

```text
<Signal out [V]: C1:c, freq>
(61,)
```

Looping over a Signal goes along its first axis, giving `s[0]`, `s[1]` and so
on. In the single sweep `mysweep/ac1` every run has the same frequencies, so the
whole sweep is one array, with one frequency axis for all runs. Looping gives
the same rows one run at a time:

```python
swept = db["mysweep/ac1"]["out"]
freq = swept.axes[1].values
print(swept.values.shape, freq.shape)

for r, run in zip(swept.axes[0].values, swept):
    print(f"R1:r = {r:g}: {len(run.axes[0].values)} frequencies, {len(run.values)} values")
```

```text
(3, 61) (61,)
R1:r = 1000: 61 frequencies, 61 values
R1:r = 2000: 61 frequencies, 61 values
R1:r = 3000: 61 frequencies, 61 values
```

`at()` selects by value instead, on any axis. A value has to match a point of
the axis, up to float rounding. It never picks the nearest point, and never
interpolates:

```python
print(out.at({"C1:c": 2e-6}).values.shape)
print(out.at({"R1:r": 2000, "C1:c": 1e-6}))

try:
    out.at({"R1:r": 2500})
except ValueError as error:
    print(error)
```

```text
(3, 61)
<Signal out [V]: freq>
R1:r = 2500: no point matches; nearest: 2000, 3000, 1000
```

A sweep that varies several parameters together, such as a paramset sweep, is
one axis. Its `values` raise, and `axis.parameters` holds each parameter's
values instead.

## Ragged results

A transient picks its own time steps, so the runs of a swept or Monte Carlo
transient usually have different time points. Here the time axis is ragged: it
has no single set of values, so neither it nor the Signal's `values` can be one
array, and both raise and say why. `ragged` says so beforehand:

```python
tran = db["mymonte/tran1"]["out"]
print(tran.ragged)
print(tran.axes)

try:
    tran.values
except ValueError as error:
    print(error)
```

```text
True
(<Axis iteration [real]: 3 points>, <Axis time [s]: ragged>)
'out' in 'mymonte/tran1' is not one array: the time axis differs between the leaf files (62 to 63 points); index the outer axes first, such as s[0]
```

The outer axis is not ragged, and one run is a Signal with its own time axis.
Looping as for the ac sweep above gives one run at a time, each with its time
values and the values that belong to them:

```python
for iteration, run in zip(tran.axes[0].values, tran):
    time = run.axes[0].values
    values = run.values
    print(f"run {iteration:g}: {len(time)} time points, {len(values)} values")
```

```text
run 1: 62 time points, 62 values
run 2: 62 time points, 62 values
run 3: 63 time points, 63 values
```

`tran[2]` or `tran.at({"iteration": 3})` gives a single run the same way.

Nothing is padded or resampled.

## Missing files

A run that was stopped, or a folder that was partly cleaned up, has a logFile
that names files that aren't there. The folder still opens, and the listing
marks such an analysis with, say, `(1 file missing)`. Here the Monte Carlo
stopped before its third run:

```python
stopped = psf.Database("./stopped.raw")
tran1 = stopped["mymonte/tran1"]
print([file.name for file in tran1.missing])

for run in tran1["out"]:
    try:
        print(len(run.values))
    except FileNotFoundError as error:
        print(error)
```

```text
['mymonte-003_tran1.tran.tran']
62
62
'out' in 'mymonte/tran1': mymonte-003_tran1.tran.tran is missing
```

The runs that are there read as usual. The whole Signal is not one array, so
its `values` raise a `ValueError` that names the missing file.

## Single values and structs

An operating point has no axes, and `value` gives its one value. Under a sweep
it has only the sweep's axes.

```python
print(db["myop"]["out"].value)
print(db["mysweep/dc1"]["out"].values.shape)
```

```text
1.0
(3, 51)
```

Some quantities are structs, such as the operating point of a device or a
noise contribution. Their `fields` names the members, and `field()` gives one
of them as a Signal of its own:

```python
c1 = db["myinfo_Oppoint"]["C1"]
print(c1.fields)
print(c1.field("cap").value)
```

```text
('trise', 'v', 'cap')
1e-06
```

Strings come as numpy object arrays, so they keep the shape of their axes.

## One file

Behind every Signal are PSF files, and `files` gives their paths, shaped like
the outer axes. Where a Signal spans one file, `file` gives that file as the
Database read it:

```python
print(out.files.shape)
print(out[1, 2].file.path)
```

```text
(3, 3)
rc_lowpass.raw/mysweep-001_mynestedsweep-002_ac2.ac
```

`psf.File()` reads one file on its own, with or without a logFile. A
file holds its header, its types and its variables. In a swept file, `sweep`
is the variable along which the others are written:

```python
f = psf.File("./rc_lowpass.raw/myac.ac")
print(f.sweep)
print([variable.name for variable in f.traces])
print(f["out"].values.shape, f["out"].values.dtype)
```

```text
<Variable freq [Hz]: float64>
['in', 'out', 'Vin:p']
(61,) complex128
```

Opening a file reads the declarations only. Values are read when they are first asked
for, and a windowed psfbin file reads only the column asked for.

## Errors

Everything raised about a damaged or unreadable file derives from
`PsfParserError`, so one `except` covers a folder of files:

- `PsfParseError`: a file is malformed, truncated, or not PSF at all.
- `PsfStructureError`: a file parsed, but the result breaks a rule every PSF
  file meets, which points to a bug in this package.

Misuse raises the usual exceptions: `KeyError` for a name that isn't there,
`IndexError` past the end of an axis, `ValueError` for a selection that matches
nothing. A folder without a logFile raises `FileNotFoundError`, and its files
can still be read one by one with `psf.File()`.
