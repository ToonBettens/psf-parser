"""`python -m psf_parser PATH`, the same as the `psf-parser` command."""

import sys

from psf_parser._cli import main

sys.exit(main())
