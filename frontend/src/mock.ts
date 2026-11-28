import type { EventoBackend, RespostaVitima } from "./contrato";

const PERGUNTAS: EventoBackend[] = [
  {
    tipo: "pergunta",
    pergunta_id: "p1",
    pergunta_original: "a pessoa tá respirando?",
    pergunta_simples: "A pessoa está respirando?",
    opcoes: [
      { id: "sim", icone: "sim", rotulo: "Sim" },
      { id: "nao", icone: "nao", rotulo: "Não" },
      { id: "nao_sei", icone: "nao_sei", rotulo: "Não sei" },
    ],
    permite_texto_livre: true,
  },
  {
    tipo: "pergunta",
    pergunta_id: "p2",
    pergunta_original: "ele tá armado?",
    pergunta_simples: "Ele tem arma?",
    opcoes: [
      { id: "arma", icone: "arma", rotulo: "Tem arma" },
      { id: "sem_arma", icone: "sem_arma", rotulo: "Sem arma" },
      { id: "nao_sei", icone: "nao_sei", rotulo: "Não sei" },
    ],
    permite_texto_livre: true,
  },
];

export function criarCasoMock(): Promise<{ caso_id: string }> {
  return new Promise((r) => setTimeout(() => r({ caso_id: "mock123" }), 500));
}

export function conectarMock(aoEvento: (e: EventoBackend) => void) {
  const timers: number[] = [];
  let indice = 0;
  const agendar = (ms: number, fn: () => void) => timers.push(window.setTimeout(fn, ms));

  agendar(0, () => aoEvento({ tipo: "estado", estado: "ligando" }));
  agendar(2000, () => aoEvento({ tipo: "estado", estado: "central_atendeu" }));
  agendar(3000, () => aoEvento({ tipo: "estado", estado: "dados_repassados" }));
  agendar(5000, () => aoEvento(PERGUNTAS[0]));

  return {
    enviar(r: RespostaVitima) {
      console.log("[mock] resposta", r);
      if (r.tipo === "nao_entendi") {
        agendar(1500, () => aoEvento(PERGUNTAS[indice]));
        return;
      }
      indice += 1;
      if (indice < PERGUNTAS.length) {
        agendar(3000, () => aoEvento(PERGUNTAS[indice]));
      } else {
        agendar(1500, () => aoEvento({ tipo: "estado", estado: "socorro_confirmado" }));
      }
    },
    fechar() {
      timers.forEach(clearTimeout);
    },
  };
}
