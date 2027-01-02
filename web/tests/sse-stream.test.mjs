import assert from "node:assert/strict";
import test from "node:test";
import { compressStream } from "../src/lib/api.ts";

test("cancelling compression before the first read aborts the fetch signal", async (t) => {
  const controller = new AbortController();
  const originalSignal = controller.signal;
  let calls = 0;

  const fetchMock = t.mock.method(globalThis, "fetch", async (url, init) => {
    calls += 1;
    assert.equal(url, "/api/compress");
    assert.equal(init?.method, "POST");
    assert.equal(init?.signal, originalSignal);
    assert.deepEqual(JSON.parse(init?.body), { name: "demo.gguf", target: "IQ1_S" });
    init.signal.throwIfAborted();
    throw new Error("fetch should have thrown AbortError");
  });

  const stream = compressStream("demo.gguf", controller.signal);
  controller.abort();

  await assert.rejects(async () => {
    await stream.next();
  }, { name: "AbortError" });

  assert.equal(fetchMock.mock.callCount(), 1);
  assert.equal(calls, 1);
});
