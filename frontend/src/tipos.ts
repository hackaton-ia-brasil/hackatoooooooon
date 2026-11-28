import type { EstadoLigacao, EventoPergunta } from "./contrato";

export type Tela = "configurar" | "servico" | "endereco" | "ajuste" | "ligando" | "conversa";

export interface Local {
  endereco: string;
  curto: string;
  lat: number;
  lon: number;
  corrigido: boolean;
}

export interface StatusLigacao {
  atual: EstadoLigacao;
  atendeu: boolean;
  repassado: boolean;
  confirmado: boolean;
  caiu: boolean;
}

export type Pergunta = EventoPergunta;
