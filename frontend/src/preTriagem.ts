import type { Opcao, Servico } from "./contrato";

export interface PerguntaPre {
  id: string;
  texto: string;
  curto: string;
  opcoes: Opcao[];
}

const NAO_SEI: Opcao = { id: "nao_sei", icone: "nao_sei", rotulo: "Não sei" };
const NAO: Opcao = { id: "nao", icone: "nao", rotulo: "Não" };
const sim = (icone = "sim"): Opcao => ({ id: "sim", icone, rotulo: "Sim" });

export const PRE_TRIAGEM: Record<Servico, PerguntaPre[]> = {
  samu: [
    {
      id: "samu_quem",
      texto: "Quem precisa de ajuda?",
      curto: "Quem",
      opcoes: [
        { id: "eu", icone: "eu", rotulo: "Eu" },
        { id: "outra_pessoa", icone: "outra_pessoa", rotulo: "Outra pessoa" },
        NAO_SEI,
      ],
    },
    { id: "samu_acordada", texto: "A pessoa está acordada?", curto: "Acordada", opcoes: [sim(), NAO, NAO_SEI] },
    { id: "samu_respirando", texto: "A pessoa está respirando?", curto: "Respirando", opcoes: [sim(), NAO, NAO_SEI] },
    { id: "samu_sangue", texto: "Tem sangue?", curto: "Sangue", opcoes: [sim("sangue"), NAO, NAO_SEI] },
  ],
  policia: [
    { id: "pol_agressor", texto: "O agressor ainda está aí?", curto: "Agressor aí", opcoes: [sim(), NAO, NAO_SEI] },
    {
      id: "pol_arma",
      texto: "Ele tem arma?",
      curto: "Arma",
      opcoes: [
        { id: "arma", icone: "arma", rotulo: "Tem arma" },
        { id: "sem_arma", icone: "sem_arma", rotulo: "Sem arma" },
        NAO_SEI,
      ],
    },
    { id: "pol_ferido", texto: "Alguém está ferido?", curto: "Ferido", opcoes: [sim("ferido"), NAO, NAO_SEI] },
    { id: "pol_escondido", texto: "Você está escondido?", curto: "Escondido", opcoes: [sim("escondido"), NAO, NAO_SEI] },
  ],
  bombeiros: [
    {
      id: "bomb_fogo",
      texto: "Tem fogo ou fumaça?",
      curto: "Fogo/fumaça",
      opcoes: [
        { id: "fogo", icone: "fogo", rotulo: "Fogo" },
        { id: "fumaca", icone: "fumaca", rotulo: "Fumaça" },
        NAO_SEI,
      ],
    },
    { id: "bomb_preso", texto: "Tem alguém preso?", curto: "Preso", opcoes: [sim("preso"), NAO, NAO_SEI] },
    { id: "bomb_ferido", texto: "Alguém está ferido?", curto: "Ferido", opcoes: [sim("ferido"), NAO, NAO_SEI] },
  ],
};

export function semRetornoEntre(perguntaId: string, opcaoId: string) {
  return perguntaId === "samu_acordada" && opcaoId === "nao";
}
