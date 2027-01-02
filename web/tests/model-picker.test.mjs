import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

let server;
let ModelPicker;

before(async () => {
  server = await createServer({
    root: fileURLToPath(new URL('../', import.meta.url)),
    configFile: false,
    appType: 'custom',
    server: { middlewareMode: true, watch: null, hmr: false },
    optimizeDeps: { noDiscovery: true, include: [] },
  });
  ({ ModelPicker } = await server.ssrLoadModule('/src/components/ModelPicker.tsx'));
});

after(async () => {
  await server?.close();
});

const models = [
  { name: 'one.gguf', source: 'local', size_bytes: 1024, quant: 'Q4_K_M', multimodal: false },
  { name: 'two.gguf', source: 'local', size_bytes: 2048, quant: 'Q4_K_M', multimodal: false },
];

function renderButtons(selected) {
  const html = renderToStaticMarkup(
    createElement(ModelPicker, { models, selected, onSelect: () => {} }),
  );
  return [...html.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)].map(([, attrs, body]) => ({
    attrs,
    text: body.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim(),
  }));
}

test('marks no button as current when selected is null', () => {
  const buttons = renderButtons(null);
  assert.equal(buttons.length, 2);
  for (const button of buttons) {
    assert.doesNotMatch(button.attrs, /\baria-current=/);
  }
});

test('marks only the selected model button with aria-current="true"', () => {
  const firstSelected = renderButtons(models[0]);
  assert.match(firstSelected[0].attrs, /\baria-current="true"/);
  assert.doesNotMatch(firstSelected[1].attrs, /\baria-current=/);

  const secondSelected = renderButtons(models[1]);
  assert.doesNotMatch(secondSelected[0].attrs, /\baria-current=/);
  assert.match(secondSelected[1].attrs, /\baria-current="true"/);
});
