import type { CriarCasoRequest, CriarCasoResponse, EventoBackend, MensagemApp, Servico } from "./contrato";
import { conectarMock, criarCasoMock } from "./mock";

export const MOCK = import.meta.env.VITE_MOCK === "true";

export interface Conexao {
  enviar: (m: MensagemApp) => void;
  fechar: () => void;
}

export async function criarCaso(dados: CriarCasoRequest): Promise<CriarCasoResponse> {
  if (MOCK) return criarCasoMock();
  const resp = await fetch("/api/casos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return resp.json();
}

export function conectar(
  casoId: string,
  servico: Servico,
  aoEvento: (e: EventoBackend) => void,
  aoCair: () => void,
): Conexao {
  if (MOCK) return conectarMock(servico, aoEvento);
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/casos/${casoId}`);
  const fila: string[] = [];
  let fechadoPorMim = false;
  ws.onopen = () => {
    fila.splice(0).forEach((m) => ws.send(m));
  };
  ws.onmessage = (msg) => {
    try {
      aoEvento(JSON.parse(msg.data));
    } catch (err) {
      console.error("evento inválido", err);
    }
  };
  ws.onclose = () => {
    if (!fechadoPorMim) aoCair();
  };
  return {
    enviar(r) {
      const m = JSON.stringify(r);
      if (ws.readyState === WebSocket.OPEN) ws.send(m);
      else fila.push(m);
    },
    fechar() {
      fechadoPorMim = true;
      ws.close();
    },
  };
}
