export function humanizeBytes(n: number): string {
  if (!isFinite(n) || n <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v.toFixed(v >= 100 || i === 0 ? 0 : 2)} ${units[i]}`;
}

export function ratioPct(input: number, output: number): string {
  if (!input) return "—";
  const pct = ((Math.abs(output - input) / input) * 100).toFixed(1);
  if (output !== input && pct === "0.0") return "<0.1%";
  return `${pct}%`;
}

const PHI_FAMILY_RE = /(?<![a-z])phi(?![a-z])/;

function matchesFamily(text: string, family: string): boolean {
  return family === "phi" ? PHI_FAMILY_RE.test(text) : text.includes(family);
}

export function inferFamily(model: { family: string | null; architecture: string | null; name: string }): string {
  // Mistral models can report "llama" as their GGUF architecture.
  const families = ["gemma", "llama", "mistral", "phi", "qwen"];
  const name = model.name.toLowerCase();
  const byName = families.find((family) => matchesFamily(name, family));
  if (byName) return byName;

  const metadata = `${model.architecture ?? ""} ${model.family ?? ""}`.toLowerCase();
  return families.find((family) => matchesFamily(metadata, family)) ?? "model";
}
