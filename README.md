# psf-parser

A pure-Python reader for Cadence **PSF (Parameter Storage Format)** databases and files.
It supports both the ASCII (`psfascii`) and binary (`psfbin`) formats.

> **Note:**
> While Spectre uses psfbin as the default output format for most simulations, transient simulations typically use the psfxl format, which this parser does not support. To avoid issues, set the output format explicitly to psfbin:
>
> ```bash
> spectre netlist.scs -format psfbin
> ```

## Installation

```bash
pip install psf-parser
```

It needs Python 3.11 or newer, and has only one dependency in numpy (for output arrays).

## Example

Open the PSF database at `./raw`, take the signal `out` of the ac
analysis `myac` inside the sweep `mysweep`, and print its shape and axes.
Spectre wrote one file per sweep point, and it comes back as one array:

```python
import psf_parser as psf

db = psf.Database("./raw")
out = db["mysweep/myac"]["out"]
print(out.values.shape, [axis.name for axis in out.axes])
```

```text
(3, 61) ['R1:r', 'freq']
```

See the [guide](docs/guide.md) for how to use the package.

## Command line

`psf-parser` prints what a raw folder holds, every analysis with its axes and
size, or the variables of a single file:

```bash
psf-parser ./raw
psf-parser ./raw/myac.ac
```

## What is tested

The PSF specification is not publicly available, so psf-parser is built
from the files Spectre writes, and it is as good as the files it is tested
against. The test corpus is generated on Spectre 25.1, supplemented with a few
runs on 23.1 and 21.1. Every run is written in both psfascii and psfbin, and
together they cover:

- dc, ac, tran, noise, xf, pz, sp, stb, sens, dcmatch and info
- pss, pac, pxf, psp, pnoise and pstb
- qpss, qpac, qpnoise, hb, hbac and envlp
- sweeps, nested sweeps, paramset sweeps and Monte Carlo

The netlists are in `tests/netlists/`. A file that fails to read, or reads
wrong, is the most useful thing to report: please open an issue with the
analysis, the format, the Spectre version and, if it can be shared, the file.

## License

[MIT](LICENSE).

## Acknowledgements

This project builds on the prior work of:

- [`psf_utils`](https://github.com/kenkundert/psf_utils), a psfascii parser
  built with PLY.
- [`libpsf`](https://github.com/henjo/libpsf), the original reverse-engineering
  of the binary PSF format.
