import assert from "node:assert/strict";
import test from "node:test";
import { sseStream } from "../src/lib/api.ts";

const expected = [
  { type: "token", text: "café" },
  { type: "done", tokens: 1 },
];

async function checkFrames(t, splitBytes) {
  let chunks;
  t.mock.method(globalThis, "fetch", async () =>
    new Response(new ReadableStream({
      start(controller) {
        for (const chunk of chunks) controller.enqueue(chunk);
        controller.close();
      },
    })),
  );

  for (const eol of ["\n", "\r\n"]) {
    const body = new TextEncoder().encode(
      `data: {"type":"token","text":"café"}${eol}${eol}data: {"type":"done","tokens":1}${eol}${eol}`,
    );
    chunks = splitBytes
      ? Array.from(body, (byte) => Uint8Array.of(byte))
      : [body];

    const events = [];
    for await (const event of sseStream("/api/inference", {})) events.push(event);
    assert.deepEqual(events, expected, eol === "\n" ? "LF framing" : "CRLF framing");
  }
}

test("sseStream reads LF and CRLF frames in one chunk", async (t) => {
  await checkFrames(t, false);
});

test("sseStream reads LF and CRLF frames split one byte at a time", async (t) => {
  await checkFrames(t, true);
});
