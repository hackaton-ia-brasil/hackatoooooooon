import type {
  CriarCasoRequest,
  CriarCasoResponse,
  EstadoLigacao,
  EventoBackend,
  MensagemApp,
  Opcao,
  Servico,
} from "./contrato";
import { iconeConhecido } from "./components/IconeOpcao";
import { conectarMock, criarCasoMock } from "./mock";

export const MOCK = import.meta.env.VITE_MOCK === "true";

const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

export interface Conexao {
  enviar: (m: MensagemApp) => void;
  fechar: () => void;
}

const TIPO_BACKEND: Record<Servico, string> = { policia: "policia", bombeiros: "bombeiro", samu: "samu" };

const ESTADO_BACKEND: Record<string, EstadoLigacao | null> = {
  montado: null,
  ligando: "ligando",
  atendeu: "central_atendeu",
  central_atendeu: "central_atendeu",
  dados_repassados: "dados_repassados",
  socorro_confirmado: "socorro_confirmado",
  sem_confirmacao: "sem_confirmacao",
  ligacao_caiu: "ligacao_caiu",
};

export async function criarCaso(dados: CriarCasoRequest): Promise<CriarCasoResponse> {
  if (MOCK) return criarCasoMock();
  const resp = await fetch(`${BASE}/casos`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tipo: TIPO_BACKEND[dados.servico],
      lat: dados.lat,
      lon: dados.lon,
      endereco: dados.endereco,
      complemento: "",
      referencia: dados.endereco_corrigido ? "endereço ajustado pela pessoa" : "",
      num_pessoas: 1,
      triagem: [],
    }),
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const caso = await resp.json();
  return { caso_id: caso.caso_id ?? caso.id };
}

function urlWs(casoId: string) {
  if (BASE) return `${BASE.replace(/^http/, "ws")}/ws/${casoId}`;
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${location.host}/ws/${casoId}`;
}

let contadorPerguntas = 0;

function traduzir(bruto: Record<string, unknown>): EventoBackend | null {
  if (bruto.tipo === "estado") {
    const estado = ESTADO_BACKEND[String(bruto.estado)];
    return estado ? { tipo: "estado", estado } : null;
  }
  if (bruto.tipo === "pergunta") {
    const opcoes = ((bruto.opcoes as Opcao[]) ?? []).map((o) => ({
      ...o,
      icone: iconeConhecido(o.icone) ? o.icone : iconeConhecido(o.id) ? o.id : o.icone,
    }));
    contadorPerguntas += 1;
    return {
      tipo: "pergunta",
      pergunta_id: String(bruto.pergunta_id ?? bruto.id ?? `p${contadorPerguntas}`),
      pergunta_original: String(bruto.pergunta_original ?? bruto.pergunta_simples ?? ""),
      pergunta_simples: String(bruto.pergunta_simples ?? ""),
      opcoes,
      permite_texto_livre: bruto.permite_texto_livre !== false,
    };
  }
  return null;
}

export function conectar(
  casoId: string,
  servico: Servico,
  aoEvento: (e: EventoBackend) => void,
  aoCair: () => void,
): Conexao {
  if (MOCK) return conectarMock(servico, aoEvento);
  const ws = new WebSocket(urlWs(casoId));
  const fila: string[] = [];
  let fechadoPorMim = false;
  let ligou = false;
  const cair = () => {
    if (fechadoPorMim) return;
    fechadoPorMim = true;
    ws.close();
    aoCair();
  };
  ws.onopen = () => {
    fila.splice(0).forEach((m) => ws.send(m));
    if (ligou) return;
    ligou = true;
    fetch(`${BASE}/casos/${casoId}/ligar`, { method: "POST" })
      .then((r) => {
        if (!r.ok) {
          console.error("ligar falhou", r.status);
          cair();
        }
      })
      .catch((err) => {
        console.error("ligar falhou", err);
        cair();
      });
  };
  ws.onmessage = (msg) => {
    try {
      const e = traduzir(JSON.parse(msg.data));
      if (e) aoEvento(e);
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
