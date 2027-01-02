import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

let server;
let VitalsCards;

before(async () => {
  // Render the shipped TSX component without a web server or inference backend.
  server = await createServer({
    root: fileURLToPath(new URL('../', import.meta.url)),
    configFile: false,
    appType: 'custom',
    server: { middlewareMode: true, watch: null, hmr: false },
    optimizeDeps: { noDiscovery: true, include: [] },
  });
  ({ VitalsCards } = await server.ssrLoadModule('/src/components/VitalsCards.tsx'));
});

after(async () => { await server?.close(); });

function cardText(artifact) {
  return renderToStaticMarkup(createElement(VitalsCards, { artifact }))
    .replace(/<[^>]*>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

const gib = 1024 ** 3;

test('compressed artifact reports file sizes, not measured RAM or speed', () => {
  assert.equal(cardText({ inputBytes: 4 * gib, outputBytes: 2 * gib,
    outputPath: 'sample.gguf', ratio: 0.5, quant: 'IQ1_S' }),
  'Disk space saved 2.00 GB 50.0% smaller on disk File size ratio 2.0× Input / output file size New file 2.00 GB IQ1_S');
});

test('larger output reports extra space as a percentage of the input', () => {
  assert.equal(cardText({ inputBytes: 2 * gib, outputBytes: 3 * gib,
    outputPath: 'sample.gguf', ratio: 1.5, quant: 'IQ1_S' }),
  'Extra disk space 1.00 GB 50.0% larger on disk File size ratio 0.7× Input / output file size New file 3.00 GB IQ1_S');
});

test('equal sizes report no change', () => {
  assert.equal(cardText({ inputBytes: 2 * gib, outputBytes: 2 * gib,
    outputPath: 'sample.gguf', ratio: 1, quant: 'IQ1_S' }),
  'Disk space change 0 B Same size on disk File size ratio 1.0× Input / output file size New file 2.00 GB IQ1_S');
});

test('empty state keeps placeholders without a performance claim', () => {
  assert.equal(cardText(null),
    'Disk space saved — compress a model to populate File size ratio — Input / output file size New file — IQ1_S');
});

test('Playground labels the populated prompt field', async () => {
  const { Playground } = await server.ssrLoadModule('/src/components/Playground.tsx');
  const model = { name: 'local.gguf', path: 'local.gguf', quant: 'F16', architecture: 'llama' };
  const html = renderToStaticMarkup(createElement(Playground, { model, artifact: null }));
  assert.match(html, /<label\b[^>]*for="playground-prompt"[^>]*>Prompt<\/label>/);
  assert.match(html, /<textarea\b[^>]*id="playground-prompt"[^>]*>Explain why 1-bit quantization works in one short paragraph\.<\/textarea>/);
});

test('Playground describes the measurements shown in both panels', async () => {
  const { Playground } = await server.ssrLoadModule('/src/components/Playground.tsx');
  const model = { name: 'local.gguf', path: 'local.gguf', quant: 'F16', architecture: 'llama' };
  const html = renderToStaticMarkup(createElement(Playground, { model, artifact: null }));
  const [description, original, compressed] = html.split(/>(?:Original|1-bit)</)
    .map(part => part.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '));
  assert.doesNotMatch(description, /\b(RAM|memory)\b/i);
  assert.match(description, /answers.*decode speed.*token counts.*elapsed time/i);
  for (const panel of [original, compressed]) {
    assert.match(panel, /tokens\/s.*\btokens\b.*elapsed/);
  }
});

test('Playground individual run buttons include their panel titles', async () => {
  const { Playground } = await server.ssrLoadModule('/src/components/Playground.tsx');
  const model = { name: 'local.gguf', path: 'local.gguf', quant: 'F16', architecture: 'llama' };
  const artifact = { inputBytes: 4 * gib, outputBytes: 2 * gib,
    outputPath: 'sample.gguf', ratio: 0.5, quant: 'IQ1_S' };
  for (const compressed of [null, artifact]) {
    const html = renderToStaticMarkup(createElement(Playground, { model, artifact: compressed }));
    const names = [...html.matchAll(/<button\b[^>]*>([^<]*)<\/button>/g)]
      .map(([, text]) => text.trim());
    assert.deepEqual(names, ['Run both', 'Run Original', 'Run 1-bit']);
  }
});

test('Run both is disabled until a compressed artifact is available', async () => {
  const { Playground } = await server.ssrLoadModule('/src/components/Playground.tsx');
  const model = { name: 'local.gguf', path: 'local.gguf', quant: 'F16', architecture: 'llama' };
  const buttons = (artifact) => {
    const html = renderToStaticMarkup(createElement(Playground, { model, artifact }));
    return [...html.matchAll(/<button([^>]*)>([^<]*)<\/button>/g)]
      .map(([, attrs, text]) => ({ text: text.trim(), disabled: /\bdisabled\b/.test(attrs) }));
  };
  // Order: "Run both", "Run Original", "Run 1-bit".
  assert.deepEqual(buttons(null).map(b => b.disabled), [true, false, true]);
  const artifact = { inputBytes: 4 * gib, outputBytes: 2 * gib,
    outputPath: 'sample.gguf', ratio: 0.5, quant: 'IQ1_S' };
  assert.deepEqual(buttons(artifact).map(b => b.disabled), [false, false, false]);
});

for (const [source, name, expected] of [
  ['gguf', 'demo.v2.gguf', 'demo.v2.IQ1_S.gguf'],
  ['gguf', 'demo.GgUf', 'demo.IQ1_S.gguf'],
  ['gguf', 'demo.gguf.backup.gguf', 'demo.gguf.backup.IQ1_S.gguf'],
  ['gguf', 'demo.gguf.backup', 'demo.gguf.backup.IQ1_S.gguf'],
  ['gguf', 'demo copy.gguf', 'demo copy.IQ1_S.gguf'],
  ['ollama', 'library/mistral:7b', 'mistral_7b.IQ1_S.gguf'],
  ['ollama', 'library/demo.gguf', 'demo.gguf.IQ1_S.gguf'],
]) {
  test(`DownloadCard suggests the correct filename for ${source} ${name}`, async () => {
    const { DownloadCard } = await server.ssrLoadModule('/src/components/DownloadCard.tsx');
    const model = { source, name };
    const artifact = { inputBytes: 4 * gib, outputBytes: 2 * gib,
      outputPath: '/scratch/result 1.gguf', ratio: 0.5, quant: 'IQ1_S' };
    const html = renderToStaticMarkup(createElement(DownloadCard, { model, artifact }));
    const visibleName = html.match(/<span class="font-mono text-base text-\[--color-ink-50\]">([^<]+)<\/span>/)?.[1];
    const link = html.match(/<a\b[^>]*href="([^"]*)"[^>]*download="([^"]*)"/);
    assert.ok(link, 'download link is rendered');
    const url = new URL(link[1], 'https://example.test');
    assert.equal(url.pathname, '/api/download/result%201.gguf');
    assert.deepEqual([visibleName, link[2], url.searchParams.get('as_name')],
      [expected, expected, expected]);
  });
}

test('ShrinkPanel enables only supported models and explains why others are disabled', async () => {
  const { ShrinkPanel } = await server.ssrLoadModule('/src/components/ShrinkPanel.tsx');
  for (const [quant, multimodal, disabled, tinyWarning] of [
    ['F16', false, false, false],
    ['iq1_s', false, true, true],
    ['F16', true, true, false],
  ]) {
    const model = { name: 'local.gguf', path: 'local.gguf', source: 'gguf',
      size_bytes: gib, family: null, architecture: 'llama', quant, multimodal };
    const html = renderToStaticMarkup(createElement(ShrinkPanel, {
      model, onCompressed: () => {},
    }));
    const button = [...html.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)]
      .find(([, , content]) => content.includes('Shrink to 1-bit'));
    assert.ok(button, 'shrink button is rendered');
    assert.equal(/\sdisabled(?:\s|=|$)/.test(button[1]), disabled, `${quant}, multimodal=${multimodal}`);
    const text = html.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
    assert.equal(text.includes('This model is already '), tinyWarning);
    assert.equal(text.includes('Multimodal model — not supported'), multimodal);
  }
});
