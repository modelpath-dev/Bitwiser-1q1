import assert from "node:assert/strict";
import test from "node:test";
import { inferFamily } from "../src/lib/format.ts";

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
