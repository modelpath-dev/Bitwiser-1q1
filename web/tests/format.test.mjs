import assert from "node:assert/strict";
import test from "node:test";
import { inferFamily, ratioPct } from "../src/lib/format.ts";

test("a recognized model name takes precedence over GGUF metadata", () => {
  assert.equal(
    inferFamily({ name: "Mistral-7B-Instruct.gguf", family: "llama", architecture: "llama" }),
    "mistral",
  );
});

test("generic filenames fall back to architecture or family", () => {
  assert.equal(inferFamily({ name: "local.gguf", family: null, architecture: "QWEN2" }), "qwen");
  assert.equal(inferFamily({ name: "local.gguf", family: "Phi", architecture: null }), "phi");
});

test("unknown names and metadata keep the generic label", () => {
  assert.equal(inferFamily({ name: "local.gguf", family: null, architecture: "other" }), "model");
});

test("Dolphin filenames do not match the phi family", () => {
  assert.equal(inferFamily({ name: "Dolphin.gguf", family: null, architecture: "llama" }), "llama");
  assert.equal(inferFamily({ name: "Dolphin.gguf", family: null, architecture: null }), "model");
});

test("Phi filenames continue to match the phi family", () => {
  for (const name of ["Phi-3.gguf", "Phi3.gguf", "microsoft/Phi-4-mini.gguf"]) {
    assert.equal(inferFamily({ name, family: null, architecture: "llama" }), "phi");
  }
});

test("tiny file-size changes do not round to 0.0%", () => {
  assert.equal(ratioPct(10000, 9999), "<0.1%");
  assert.equal(ratioPct(10000, 10001), "<0.1%");
});

test("identical sizes keep 0.0% and zero input keeps the placeholder", () => {
  assert.equal(ratioPct(10000, 10000), "0.0%");
  assert.equal(ratioPct(0, 10000), "—");
});

test("ordinary file-size changes keep one decimal place", () => {
  assert.equal(ratioPct(10000, 9000), "10.0%");
  assert.equal(ratioPct(10000, 11250), "12.5%");
});
