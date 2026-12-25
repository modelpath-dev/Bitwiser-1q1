import struct
import tempfile
import unittest
from pathlib import Path

import scanner


def _gguf_kv_str(key: str, value: str) -> bytes:
    k, v = key.encode(), value.encode()
    return struct.pack("<Q", len(k)) + k + struct.pack("<I", 8) + struct.pack("<Q", len(v)) + v


def _gguf_kv_u32(key: str, value: int) -> bytes:
    k = key.encode()
    return struct.pack("<Q", len(k)) + k + struct.pack("<I", 4) + struct.pack("<I", value)


def write_gguf(path: Path, file_type: int) -> None:
    kvs = [_gguf_kv_str("general.architecture", "llama"), _gguf_kv_u32("general.file_type", file_type)]
    header = b"GGUF" + struct.pack("<I", 3) + struct.pack("<Q", 0) + struct.pack("<Q", len(kvs))
    path.write_bytes(header + b"".join(kvs))


class ReadGgufMetadataTest(unittest.TestCase):
    def quant_for(self, file_type: int) -> str | None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.gguf"
            write_gguf(p, file_type)
            return scanner._read_gguf_metadata(p).get("quant")

    def test_known_quant_types(self):
        self.assertEqual(self.quant_for(1), "F16")
        self.assertEqual(self.quant_for(15), "Q4_K_M")

    def test_bf16_source_is_recognised(self):
        # LLAMA_FTYPE_MOSTLY_BF16 = 32 in llama.h; HF conversions commonly ship as BF16.
        self.assertEqual(self.quant_for(32), "BF16")

    def test_ternary_and_one_bit_types_are_recognised(self):
        self.assertEqual(self.quant_for(36), "TQ1_0")
        self.assertEqual(self.quant_for(40), "Q1_0")


class ScanLocalTest(unittest.TestCase):
    def test_only_regular_gguf_files_are_discovered(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "archive.gguf").mkdir()
            (root / "notes.gguf").write_text("plain text")
            write_gguf(root / "model.gguf", 15)
            (root / "bare.gguf").write_bytes(struct.pack("<4sIQQ", b"GGUF", 3, 0, 0))

            models = {m.name: m for m in scanner.scan_local([root])}
            self.assertEqual(set(models), {"model.gguf", "bare.gguf"})
            self.assertEqual(models["model.gguf"].quant, "Q4_K_M")
            self.assertIsNone(models["bare.gguf"].quant)

    def test_keeps_scanning_past_broken_symlinks(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "broken.gguf").symlink_to(root / "missing.gguf")
            write_gguf(root / "model.gguf", 15)
            self.assertEqual([m.name for m in scanner.scan_local([root])], ["model.gguf"])

    def test_keeps_scanning_past_unreadable_models(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            unreadable = root / "unreadable.gguf"
            write_gguf(unreadable, 15)
            write_gguf(root / "model.gguf", 15)
            unreadable.chmod(0)
            try:
                try:
                    with unreadable.open("rb"):
                        self.skipTest("File permissions do not prevent reading in this environment")
                except PermissionError:
                    pass
                self.assertEqual([m.name for m in scanner.scan_local([root])], ["model.gguf"])
            finally:
                unreadable.chmod(0o600)

    def test_deduplicates_resolved_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            nested = root / "nested"
            nested.mkdir()
            model = nested / "model.gguf"
            write_gguf(model, 15)
            (root / "alias.gguf").symlink_to(model)
            models = scanner.scan_local([root, nested, root])
            self.assertEqual(len(models), 1)
            self.assertEqual(Path(models[0].path).resolve(), model.resolve())


if __name__ == "__main__":
    unittest.main()
