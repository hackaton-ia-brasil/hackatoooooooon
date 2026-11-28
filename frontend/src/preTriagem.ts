import type { Opcao, Servico } from "./contrato";

export interface PerguntaPre {
  id: string;
  texto: string;
  assunto: string;
  opcoes: Opcao[];
}

const NAO_SEI: Opcao = { id: "nao_sei", icone: "nao_sei", rotulo: "Não sei" };
const sim = (rotulo: string, icone = "sim"): Opcao => ({ id: "sim", icone, rotulo });
const nao = (rotulo: string, icone = "nao"): Opcao => ({ id: "nao", icone, rotulo });

export const PRE_TRIAGEM: Record<Servico, PerguntaPre[]> = {
  samu: [
    {
      id: "samu_quem",
      texto: "Quem precisa de ajuda?",
      assunto: "Quem precisa de ajuda",
      opcoes: [
        { id: "eu", icone: "eu", rotulo: "Eu" },
        { id: "outra_pessoa", icone: "outra_pessoa", rotulo: "Outra pessoa" },
        NAO_SEI,
      ],
    },
    {
      id: "samu_acordada",
      texto: "A pessoa está acordada?",
      assunto: "Consciência",
      opcoes: [sim("Acordada"), nao("Desmaiada"), NAO_SEI],
    },
    {
      id: "samu_respirando",
      texto: "A pessoa está respirando?",
      assunto: "Respiração",
      opcoes: [sim("Respira"), nao("Não respira"), NAO_SEI],
    },
    {
      id: "samu_sangue",
      texto: "Está sangrando muito?",
      assunto: "Sangramento",
      opcoes: [sim("Sangra muito", "sangue"), nao("Pouco ou nada"), NAO_SEI],
    },
  ],
  policia: [
    {
      id: "pol_agressor",
      texto: "O agressor ainda está aí?",
      assunto: "Agressor no local",
      opcoes: [sim("Ainda está aqui"), nao("Foi embora"), NAO_SEI],
    },
    {
      id: "pol_arma",
      texto: "Ele tem arma?",
      assunto: "Arma",
      opcoes: [
        { id: "arma", icone: "arma", rotulo: "Tem arma" },
        { id: "sem_arma", icone: "sem_arma", rotulo: "Sem arma" },
        NAO_SEI,
      ],
    },
    {
      id: "pol_ferido",
      texto: "Alguém está ferido?",
      assunto: "Feridos",
      opcoes: [sim("Tem ferido", "ferido"), nao("Ninguém ferido"), NAO_SEI],
    },
    {
      id: "pol_escondido",
      texto: "Você está escondido?",
      assunto: "Pessoa escondida",
      opcoes: [sim("Estou escondido", "escondido"), nao("Não estou"), NAO_SEI],
    },
  ],
  bombeiros: [
    {
      id: "bomb_fogo",
      texto: "Tem fogo ou fumaça?",
      assunto: "Fogo",
      opcoes: [
        { id: "fogo", icone: "fogo", rotulo: "Fogo" },
        { id: "fumaca", icone: "fumaca", rotulo: "Só fumaça" },
        { id: "nao", icone: "nao", rotulo: "Sem fogo" },
        NAO_SEI,
      ],
    },
    {
      id: "bomb_preso",
      texto: "Tem alguém preso?",
      assunto: "Pessoa presa",
      opcoes: [sim("Alguém preso", "preso"), nao("Todos saíram"), NAO_SEI],
    },
    {
      id: "bomb_ferido",
      texto: "Alguém está ferido?",
      assunto: "Feridos",
      opcoes: [sim("Tem ferido", "ferido"), nao("Ninguém ferido"), NAO_SEI],
    },
  ],
};

export const PULAR_SE: Record<string, Record<string, string[]>> = {
  samu_quem: { eu: ["samu_acordada", "samu_respirando"] },
};

export function semRetornoEntre(perguntaId: string, opcaoId: string) {
  return perguntaId === "samu_acordada" && opcaoId === "nao";
}
