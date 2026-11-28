export type Marca = "iphone" | "samsung" | "pixel" | "motorola" | "xiaomi" | "outro";

interface DadosUA {
  getHighEntropyValues?: (h: string[]) => Promise<{ model?: string }>;
}

function porTexto(t: string): Marca | null {
  if (/iPhone|iPad|iPod/i.test(t)) return "iphone";
  if (/SM-|Samsung|Galaxy/i.test(t)) return "samsung";
  if (/Pixel/i.test(t)) return "pixel";
  if (/moto|motorola|XT\d{4}/i.test(t)) return "motorola";
  if (/Xiaomi|Redmi|POCO|\bMi \d|M2\d{3}|2\d{3}[A-Z0-9]{4,}/i.test(t)) return "xiaomi";
  return null;
}

export async function detectarMarca(): Promise<Marca> {
  const ua = navigator.userAgent;
  const direto = porTexto(ua);
  if (direto) return direto;
  const dados = (navigator as Navigator & { userAgentData?: DadosUA }).userAgentData;
  if (dados?.getHighEntropyValues) {
    try {
      const { model } = await dados.getHighEntropyValues(["model"]);
      if (model) return porTexto(model) ?? "outro";
    } catch {
      return "outro";
    }
  }
  return "outro";
}
