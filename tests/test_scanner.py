import json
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

    def test_metadata_after_token_array(self):
        key = b"tokenizer.ggml.tokens"
        tokens = [b"a", "café".encode("utf-8")]
        field = struct.pack("<Q", len(key)) + key
        field += struct.pack("<IIQ", 9, 8, len(tokens))
        field += b"".join(struct.pack("<Q", len(token)) + token for token in tokens)
        metadata = [
            field,
            _gguf_kv_str("general.architecture", "llama"),
            _gguf_kv_u32("general.file_type", 15),
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            header = struct.pack("<4sIQQ", b"GGUF", 3, 0, len(metadata))
            (root / "m.gguf").write_bytes(header + b"".join(metadata))
            models = scanner.scan_local([root])

        self.assertEqual(len(models), 1)
        self.assertEqual(models[0].architecture, "llama")
        self.assertEqual(models[0].quant, "Q4_K_M")

    def test_bf16_source_is_recognised(self):
        # LLAMA_FTYPE_MOSTLY_BF16 = 32 in llama.h; HF conversions commonly ship as BF16.
        self.assertEqual(self.quant_for(32), "BF16")

    def test_ternary_and_one_bit_types_are_recognised(self):
        self.assertEqual(self.quant_for(36), "TQ1_0")
        self.assertEqual(self.quant_for(40), "Q1_0")


class ScanOllamaTest(unittest.TestCase):
    def test_only_regular_gguf_blobs_are_discovered(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifests = root / "manifests/registry/library/demo"
            manifests.mkdir(parents=True)
            blobs = root / "blobs"
            blobs.mkdir()
            for tag in ("notes", "folder", "missing", "latest"):
                layer = {"mediaType": scanner.OLLAMA_MEDIA_MODEL, "digest": f"sha256:{tag}"}
                (manifests / tag).write_text(json.dumps({"layers": [layer]}))
            (blobs / "sha256-notes").write_text("plain text")
            (blobs / "sha256-folder").mkdir()
            write_gguf(blobs / "sha256-latest", 15)
            (root / "manifests/old-tag").write_bytes((manifests / "missing").read_bytes())

            models = scanner._scan_ollama_root(root)
            self.assertEqual([m.name for m in models], ["library/demo:latest"])
            self.assertEqual(models[0].architecture, "llama")
            self.assertEqual(models[0].quant, "Q4_K_M")

    def test_keeps_scanning_past_malformed_manifests_and_layers(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifests = root / "manifests/registry/library/demo"
            manifests.mkdir(parents=True)
            blobs = root / "blobs"
            blobs.mkdir()
            write_gguf(blobs / "sha256-latest", 15)
            model = {"mediaType": scanner.OLLAMA_MEDIA_MODEL, "digest": "sha256:latest"}

            malformed_manifests = [
                None, [], "bad", 1, False, {}, {"layers": []},
                {"layers": None}, {"layers": {}}, {"layers": "bad"},
                {"layers": 1}, {"layers": False},
            ]
            for i, manifest in enumerate(malformed_manifests):
                (manifests / f"bad-{i}").write_text(json.dumps(manifest))

            malformed_layers = [None, [], "bad", 1, False]
            malformed_layers.extend(
                {"mediaType": scanner.OLLAMA_MEDIA_MODEL, "digest": digest}
                for digest in (None, [], {}, 1, False)
            )
            malformed_layers.append({"mediaType": scanner.OLLAMA_MEDIA_MODEL})
            malformed_layers.append({"mediaType": "not-a-model", "digest": "sha256:latest"})
            (manifests / "latest").write_text(json.dumps({"layers": malformed_layers + [model]}))

            models = scanner._scan_ollama_root(root)
            self.assertEqual([m.name for m in models], ["library/demo:latest"])
            self.assertEqual(models[0].quant, "Q4_K_M")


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

    def test_multimodal_flag_requires_a_whole_metadata_segment(self):
        cases = {
            "image.gguf": ("clip.vision.image_size", True),
            "sound.gguf": ("clip.audio.embedding_length", True),
            "revision.gguf": ("demo.revision.count", False),
            "audiobook.gguf": ("demo.audiobook.count", False),
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name, (key, _) in cases.items():
                kvs = [_gguf_kv_u32(key, 1), _gguf_kv_u32("general.file_type", 15)]
                header = struct.pack("<4sIQQ", b"GGUF", 3, 0, len(kvs))
                (root / name).write_bytes(header + b"".join(kvs))

            models = {m.name: m for m in scanner.scan_local([root])}
            self.assertEqual(set(models), set(cases))
            for name, (_, expected) in cases.items():
                with self.subTest(name=name):
                    self.assertIs(models[name].multimodal, expected)
                    self.assertEqual(models[name].quant, "Q4_K_M")

    def test_keeps_scanning_past_broken_symlinks(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            try:
                (root / "broken.gguf").symlink_to(root / "missing.gguf")
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Symlink creation requires elevated privileges on Windows (WinError 1314)")
                raise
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
            try:
                (root / "alias.gguf").symlink_to(model)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Symlink creation requires elevated privileges on Windows (WinError 1314)")
                raise
            models = scanner.scan_local([root, nested, root])
            self.assertEqual(len(models), 1)
            self.assertEqual(Path(models[0].path).resolve(), model.resolve())

    def test_relative_root_gives_an_absolute_path(self):
        with tempfile.TemporaryDirectory(dir=".") as d:
            root = Path(d).resolve().relative_to(Path.cwd().resolve())
            model = root / "example.gguf"
            write_gguf(model, 15)
            item, = scanner.scan_local([root, root.resolve()])
            self.assertTrue(Path(item.path).is_absolute())
            self.assertEqual(Path(item.path).resolve(), model.resolve())
            self.assertEqual(item.name, "example.gguf")
            self.assertEqual(item.quant, "Q4_K_M")


if __name__ == "__main__":
    unittest.main()
