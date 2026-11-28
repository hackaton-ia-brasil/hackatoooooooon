export type Servico = "policia" | "bombeiros" | "samu";

export interface CriarCasoRequest {
  servico: Servico;
  endereco: string;
  lat: number | null;
  lon: number | null;
  endereco_corrigido: boolean;
  complemento?: string;
  referencia?: string;
}

export interface CriarCasoResponse {
  caso_id: string;
}

export type EstadoLigacao =
  | "ligando"
  | "central_atendeu"
  | "dados_repassados"
  | "socorro_confirmado"
  | "sem_confirmacao"
  | "ligacao_caiu";

export interface EventoEstado {
  tipo: "estado";
  estado: EstadoLigacao;
}

export interface Opcao {
  id: string;
  icone: string;
  rotulo: string;
}

export interface EventoPergunta {
  tipo: "pergunta";
  pergunta_id: string;
  pergunta_original: string;
  pergunta_simples: string;
  opcoes: Opcao[];
  permite_texto_livre: boolean;
}

export type EventoBackend = EventoEstado | EventoPergunta;

export interface RespostaOpcao {
  tipo: "opcao";
  pergunta_id: string;
  id: string;
}

export interface RespostaTexto {
  tipo: "texto";
  pergunta_id: string;
  texto: string;
}

export interface RespostaNaoEntendi {
  tipo: "nao_entendi";
  pergunta_id: string;
}

export type RespostaVitima = RespostaOpcao | RespostaTexto | RespostaNaoEntendi;

export interface PreResposta {
  tipo: "pre_resposta";
  pergunta_id: string;
  pergunta: string;
  assunto: string;
  id: string;
  rotulo: string;
}

export type MensagemApp = RespostaVitima | PreResposta;
