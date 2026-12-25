"""Scan a temporary directory with a tiny synthetic GGUF header and no weights."""

import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from scanner import scan_local


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        # GGUF v3 with zero tensors and one uint32 field (15 = Q4_K_M).
        key = b"general.file_type"
        header = struct.pack("<4sIQQ", b"GGUF", 3, 0, 1)
        field = struct.pack("<Q", len(key)) + key + struct.pack("<II", 4, 15)
        (root / "sample.gguf").write_bytes(header + field)
        (root / "notes.gguf").write_text("plain text")
        (root / "archive.gguf").mkdir()

        for model in scan_local([root]):
            print(f"{model.name}  {model.quant}  {model.size_bytes} bytes")


if __name__ == "__main__":
    main()
