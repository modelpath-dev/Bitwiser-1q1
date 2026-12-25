import { useEffect, useRef, useState } from 'react';
import { sseStream } from '../lib/api';

type Variant = 'q4' | 'iq1';
type Metrics = { ttft_ms: number | null; total_ms: number; tool_complete_ms: number | null; tool_calls: unknown[]; finish_reason: string; usage: { completion_tokens?: number } };
type Result = { text: string; toolText: string; metrics: Metrics | null; error: string | null; running: boolean };
type Event = { type: 'token'; text: string } | { type: 'tool_delta'; calls: { index?: number; function?: { name?: string; arguments?: string } }[] } | ({ type: 'done' } & Metrics) | { type: 'error'; message: string };
const fresh = (): Result => ({ text: '', toolText: '', metrics: null, error: null, running: false });
const label = { q4: '4-bit · Q4_K_M', iq1: '1-bit · IQ1_S' };
const ms = (n: number | null | undefined) => n == null ? '—' : `${n.toFixed(0)} ms`;

export function LocalPilot() {
  const [ready, setReady] = useState<Record<Variant, boolean>>({ q4: false, iq1: false });
  const [statusError, setStatusError] = useState<string | null>(null);
  const [prompt, setPrompt] = useState('Mujhe Jaipur mein 2026-12-15 se 2026-12-17 tak room chahiye.');
  const [system, setSystem] = useState('');
  const [tools, setTools] = useState(true);
  const [cache, setCache] = useState(true);
  const [results, setResults] = useState<Record<Variant, Result>>({ q4: fresh(), iq1: fresh() });
  const [busy, setBusy] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    const ctrl = new AbortController();
    fetch('/api/local-pilot/status', { signal: ctrl.signal }).then(async r => {
      if (!r.ok) throw new Error(`Local model status: HTTP ${r.status}`);
      const d = await r.json();
      if (mounted.current) { setReady(d.models); setSystem(d.system_prompt); }
    }).catch(e => { if (mounted.current && e.name !== 'AbortError') setStatusError(e.message); });
    return () => { mounted.current = false; ctrl.abort(); controller.current?.abort(); };
  }, []);

  function update(variant: Variant, change: Partial<Result>) {
    if (mounted.current) setResults(old => ({ ...old, [variant]: { ...old[variant], ...change } }));
  }
  async function run(variant: Variant, signal: AbortSignal) {
    update(variant, { ...fresh(), running: true });
    let text = '';
    const toolParts: Record<number, { name: string; arguments_text: string }> = {};
    try {
      for await (const event of sseStream<Event>('/api/local-pilot/chat', {
        variant, messages: [{ role: 'user', content: prompt }], system_prompt: system,
        tools_enabled: tools, cache_prompt: cache, max_tokens: 256,
      }, signal)) {
        if (event.type === 'token') { text += event.text; update(variant, { text }); }
        if (event.type === 'tool_delta') {
          for (const part of event.calls) {
            const index = part.index ?? 0;
            const current = toolParts[index] ?? { name: '', arguments_text: '' };
            current.name += part.function?.name ?? '';
            current.arguments_text += part.function?.arguments ?? '';
            toolParts[index] = current;
          }
          update(variant, { toolText: JSON.stringify(Object.values(toolParts), null, 2) });
        }
        if (event.type === 'done') update(variant, {
          metrics: event, toolText: event.tool_calls.length ? JSON.stringify(event.tool_calls, null, 2) : '',
          error: event.finish_reason === 'length' ? 'Output reached the token limit; this is not a complete response.' : (!text.trim() && !event.tool_calls.length ? 'Model returned no text or tool call.' : null),
        });
        if (event.type === 'error') update(variant, { error: event.message });
      }
    } catch (e) {
      update(variant, { error: (e as Error).name === 'AbortError' ? 'Stopped.' : (e as Error).message });
    } finally { update(variant, { running: false }); }
  }
  async function start(variants: Variant[]) {
    if (busy) return;
    setBusy(true);
    const ctrl = new AbortController(); controller.current = ctrl;
    try {
      for (const variant of variants) {
        if (ctrl.signal.aborted) break;
        await run(variant, ctrl.signal);
      }
    } finally { if (mounted.current) setBusy(false); }
  }

  return <section className="space-y-4">
    <div className="glass-strong p-6">
      <div className="text-xs uppercase tracking-[0.2em] text-[--color-accent-300]">Local pilot · Qwen3.5-4B</div>
      <h2 className="mt-2 text-2xl font-semibold">Test 4-bit and 1-bit</h2>
      <p className="mt-2 text-sm text-[--color-ink-300]">Models stay loaded on your Mac. Each run starts a fresh conversation. “Run both” runs sequentially so the models do not compete for GPU time.</p>
      {statusError && <p className="mt-3 text-rose-300">{statusError}</p>}
      <div className="mt-3 flex flex-wrap gap-2">{(['q4', 'iq1'] as Variant[]).map(v => <span key={v} className="pill">{label[v]} · {ready[v] ? 'Ready' : 'Not running'}</span>)}</div>
      <textarea aria-label="Test prompt" className="mt-5 w-full rounded-xl border border-white/10 bg-black/30 p-4 text-sm" rows={4} value={prompt} onChange={e => setPrompt(e.target.value)} disabled={busy} />
      <div className="mt-2 flex flex-wrap gap-2">
        <button className="btn-ghost text-xs" disabled={busy} onClick={() => setPrompt('Check Delhi rooms from 2026-12-10 to 2026-12-12.')}>Availability tool</button>
        <button className="btn-ghost text-xs" disabled={busy} onClick={() => setPrompt('Mujhe kisi insaan se baat karni hai.')}>Hindi transfer</button>
        <button className="btn-ghost text-xs" disabled={busy} onClick={() => setPrompt('I need a room in Delhi but have not decided the dates.')}>Missing information</button>
      </div>
      <details className="mt-4 text-sm"><summary className="cursor-pointer text-[--color-ink-300]">System prompt</summary><textarea aria-label="System prompt" rows={5} value={system} onChange={e => setSystem(e.target.value)} disabled={busy} className="mt-3 w-full rounded-xl border border-white/10 bg-black/30 p-3" /></details>
      <div className="mt-5 flex flex-wrap items-center gap-5 text-sm">
        <label><input type="checkbox" checked={tools} onChange={e => setTools(e.target.checked)} disabled={busy} className="mr-2" />Enable test hotel tools</label>
        <label><input type="checkbox" checked={cache} onChange={e => setCache(e.target.checked)} disabled={busy} className="mr-2" />Allow prompt cache</label>
        <button className="btn-primary" disabled={busy || !ready.q4 || !ready.iq1 || !prompt.trim()} onClick={() => start(['q4', 'iq1'])}>Run both</button>
        {busy && <button className="btn-ghost" onClick={() => controller.current?.abort()}>Stop</button>}
      </div>
      <p className="mt-3 text-xs text-[--color-ink-400]">Tool calls are shown for inspection. No booking, transfer or external API is executed. TTFT measures the first text or tool fragment; complete tool-call time is separate.</p>
    </div>
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">{(['q4', 'iq1'] as Variant[]).map(v => {
      const r = results[v]; return <div key={v} className="glass overflow-hidden">
        <div className="flex items-center justify-between border-b border-white/5 p-4"><h3 className="font-semibold">{label[v]}</h3><button className="btn-ghost text-xs" disabled={busy || !ready[v] || !prompt.trim()} onClick={() => start([v])}>{r.running ? 'Running…' : 'Run'}</button></div>
        <div className="min-h-56 p-4">
          {r.error && <p className="mb-3 text-sm text-rose-300">{r.error}</p>}
          <pre className="whitespace-pre-wrap break-words text-sm leading-relaxed">{r.text || (!r.toolText && !r.running ? 'Your model response will appear here.' : '')}</pre>
          {r.toolText && <pre className="mt-3 whitespace-pre-wrap break-words rounded-lg bg-black/30 p-3 text-xs text-cyan-200">{r.toolText}</pre>}
        </div>
        <div className="grid grid-cols-3 gap-3 border-t border-white/5 p-4 text-xs"><div>TTFT<p className="mt-1 text-base">{ms(r.metrics?.ttft_ms)}</p></div><div>Tool complete<p className="mt-1 text-base">{ms(r.metrics?.tool_complete_ms)}</p></div><div>Total<p className="mt-1 text-base">{ms(r.metrics?.total_ms)}</p></div></div>
      </div>;
    })}</div>
  </section>;
}
