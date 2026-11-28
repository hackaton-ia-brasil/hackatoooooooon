import { ENDERECO_DEMO } from "./servicos";
import type { Local } from "./tipos";

export interface Posicao {
  lat: number;
  lon: number;
}

export function obterPosicao(limiteMs = 10000): Promise<Posicao | null> {
  return new Promise((resolve) => {
    if (!("geolocation" in navigator)) return resolve(null);
    const t = setTimeout(() => resolve(null), limiteMs);
    navigator.geolocation.getCurrentPosition(
      (p) => {
        clearTimeout(t);
        resolve({ lat: p.coords.latitude, lon: p.coords.longitude });
      },
      () => {
        clearTimeout(t);
        resolve(null);
      },
      { enableHighAccuracy: true, timeout: limiteMs, maximumAge: 30000 },
    );
  });
}

interface RespostaNominatim {
  display_name?: string;
  address?: Record<string, string>;
}

function formatar(r: RespostaNominatim): { curto: string; completo: string } | null {
  const a = r.address;
  if (!a) return r.display_name ? { curto: r.display_name, completo: r.display_name } : null;
  const rua = a.road ?? a.pedestrian ?? a.footway ?? a.street;
  const bairro = a.suburb ?? a.neighbourhood ?? a.quarter ?? a.city_district;
  const cidade = a.city ?? a.town ?? a.village ?? a.municipality;
  const uf = a["ISO3166-2-lvl4"]?.split("-")[1] ?? a.state;
  const curto = [rua, a.house_number, bairro].filter(Boolean).join(", ");
  const local = [cidade, uf].filter(Boolean).join(" - ");
  const completo = [curto, local].filter(Boolean).join(", ");
  if (!completo) return null;
  return { curto: curto || completo, completo };
}

export async function enderecoDe(p: Posicao, corrigido: boolean): Promise<Local> {
  const coords = `${p.lat.toFixed(5)}, ${p.lon.toFixed(5)}`;
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 5000);
    const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&addressdetails=1&accept-language=pt-BR&lat=${p.lat}&lon=${p.lon}`;
    const resp = await fetch(url, { signal: ctrl.signal });
    clearTimeout(t);
    const f = resp.ok ? formatar(await resp.json()) : null;
    if (f) return { ...p, endereco: f.completo, curto: f.curto, corrigido };
  } catch (err) {
    console.warn("nominatim falhou", err);
  }
  return { ...p, endereco: `Coordenadas ${coords}`, curto: `Coordenadas ${coords}`, corrigido };
}

export function localDemo(): Local {
  return { ...ENDERECO_DEMO, curto: "Av. Epitácio Pessoa, 1000, Tambaú", corrigido: false };
}
