import type { EventoBackend, EventoPergunta, MensagemApp, Servico } from "./contrato";
import { PRE_TRIAGEM } from "./preTriagem";

const ATENDE_EM = Number(import.meta.env.VITE_MOCK_ATENDE_EM ?? 14) || 14;

const OPCOES_SIM_NAO = [
  { id: "sim", icone: "sim", rotulo: "Sim" },
  { id: "nao", icone: "nao", rotulo: "Não" },
  { id: "nao_sei", icone: "nao_sei", rotulo: "Não sei" },
];

const NOVA: Record<Servico, EventoPergunta> = {
  samu: {
    tipo: "pergunta",
    pergunta_id: "c_samu_cabeca",
    pergunta_original: "ela caiu, bateu a cabeça?",
    pergunta_simples: "A pessoa bateu a cabeça?",
    opcoes: OPCOES_SIM_NAO,
    permite_texto_livre: true,
  },
  policia: {
    tipo: "pergunta",
    pergunta_id: "c_pol_criancas",
    pergunta_original: "tem criança na casa?",
    pergunta_simples: "Tem criança aí?",
    opcoes: OPCOES_SIM_NAO,
    permite_texto_livre: true,
  },
  bombeiros: {
    tipo: "pergunta",
    pergunta_id: "c_bomb_gas",
    pergunta_original: "tem botijão de gás perto?",
    pergunta_simples: "Tem gás de cozinha perto?",
    opcoes: OPCOES_SIM_NAO,
    permite_texto_livre: true,
  },
};

export function criarCasoMock(): Promise<{ caso_id: string }> {
  return new Promise((r) => setTimeout(() => r({ caso_id: "mock123" }), 500));
}

export function conectarMock(servico: Servico, aoEvento: (e: EventoBackend) => void) {
  const timers: number[] = [];
  const preRespondidas = new Set<string>();
  let fila: EventoPergunta[] = [];
  let atual: EventoPergunta | null = null;
  const agendar = (ms: number, fn: () => void) => timers.push(window.setTimeout(fn, ms));

  const proxima = (ms: number) => {
    atual = fila.shift() ?? null;
    if (atual) {
      const p = atual;
      agendar(ms, () => aoEvento(p));
    } else {
      agendar(1500, () => aoEvento({ tipo: "estado", estado: "socorro_confirmado" }));
    }
  };

  const montarFila = () => {
    const faltou = PRE_TRIAGEM[servico].find((p) => !preRespondidas.has(p.id));
    fila = [NOVA[servico]];
    if (faltou) {
      fila.push({
        tipo: "pergunta",
        pergunta_id: faltou.id,
        pergunta_original: faltou.texto.toLowerCase(),
        pergunta_simples: faltou.texto,
        opcoes: faltou.opcoes,
        permite_texto_livre: true,
      });
    }
  };

  const atende = ATENDE_EM * 1000;
  agendar(0, () => aoEvento({ tipo: "estado", estado: "ligando" }));
  agendar(atende, () => {
    montarFila();
    aoEvento({ tipo: "estado", estado: "central_atendeu" });
  });
  agendar(atende + 1000, () => aoEvento({ tipo: "estado", estado: "dados_repassados" }));
  agendar(atende + 1000, () => proxima(1000));

  return {
    enviar(m: MensagemApp) {
      console.log("[mock] recebeu", m);
      if (m.tipo === "pre_resposta") {
        preRespondidas.add(m.pergunta_id);
        return;
      }
      if (m.tipo === "nao_entendi") {
        const p = atual;
        if (p) agendar(1500, () => aoEvento(p));
        return;
      }
      proxima(3000);
    },
    fechar() {
      timers.forEach(clearTimeout);
    },
  };
}
