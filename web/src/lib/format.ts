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
  return `${((Math.abs(output - input) / input) * 100).toFixed(1)}%`;
}

export function inferFamily(model: { family: string | null; architecture: string | null; name: string }): string {
  // Mistral models can report "llama" as their GGUF architecture.
  const families = ["gemma", "llama", "mistral", "phi", "qwen"];
  const name = model.name.toLowerCase();
  const byName = families.find((family) => name.includes(family));
  if (byName) return byName;

  const metadata = `${model.architecture ?? ""} ${model.family ?? ""}`.toLowerCase();
  return families.find((family) => metadata.includes(family)) ?? "model";
}
