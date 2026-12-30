"""Checks that the PDFs contain the fonts of the score, and not others in their place."""

import re
import sys
import zlib


def text(pdf):
    """The whole file, with its compressed parts unpacked."""
    parts = [pdf]
    for start in re.finditer(rb"stream\r?\n", pdf):
        try:
            parts.append(zlib.decompressobj().decompress(pdf[start.end():]))
        except zlib.error:
            pass
    return b"\n".join(parts)


assert len(sys.argv) == 3, sys.argv
for path in sys.argv[1:]:
    with open(path, "rb") as file:
        content = file.read()
    assert content.startswith(b"%PDF"), path
    names = set(re.findall(rb"/(?:BaseFont|FontName)\s*/(?:[A-Z]{6}\+)?([\w-]+)", text(content)))
    print(path, names)
    for font in (b"GFSSolomos", b"Neanes"):
        assert any(font in name for name in names), f"{path} has no {font.decode()}: {names}"
