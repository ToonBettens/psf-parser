"""Reading one file into a `File`, whichever encoding it is in."""

from psf_parser._ascii.parser import AsciiParser
from psf_parser._binary.parser import BinaryParser
from psf_parser.model import File

ASCII_MAGIC = b"HEADER"


def read(file: File) -> None:
    """Fill an empty File from its path, detecting psfascii or psfbin from the contents.

    Raises:
        FileNotFoundError: The path doesn't exist.
        PsfParseError: The file is not PSF, is truncated, or its declarations are malformed.
    """
    assert file.path is not None
    with open(file.path, "rb") as handle:
        is_ascii = handle.read(len(ASCII_MAGIC)) == ASCII_MAGIC

    if is_ascii:
        AsciiParser(file).read_schema()
    else:
        BinaryParser(file).read_schema()
