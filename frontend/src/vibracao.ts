// Vibração: a pessoa surda sente o andamento da ligação sem olhar a tela.
// Números = ms vibrando, pausa, vibrando...
//
// REGRAS (combinadas com o Gustavo). Ficam aqui para nenhuma tela conseguir pular:
//   - polícia: NUNCA vibra (a pessoa pode estar escondida de um agressor);
//   - SAMU e bombeiros: começa DESLIGADA; só vibra se a pessoa ligar;
//   - com o ritmo da massagem cardíaca tocando, nada mais vibra
//     (navigator.vibrate troca o padrão atual e quebraria o ritmo).
//
// Funciona no Android (Chrome/Firefox/Samsung). No iPhone o Safari não tem
// navigator.vibrate: não vibra e o app segue normal.
import type { EstadoLigacao, Servico } from "./contrato";

export type EventoVibracao = EstadoLigacao | "nova_pergunta" | "toque";

export const PADROES: Partial<Record<EventoVibracao, number[]>> = {
  toque: [30], // resposta enviada
  nova_pergunta: [150, 100, 150, 100, 150], // 3 curtas: "olha a tela, responda"
  central_atendeu: [400], // 1 longa: tem gente na linha
  dados_repassados: [200, 100, 200],
  socorro_confirmado: [600, 150, 600, 150, 600], // 3 longas: socorro a caminho
  sem_confirmacao: [100, 80, 100, 80, 100, 300, 100, 80, 100, 80, 100],
  ligacao_caiu: [100, 80, 100, 80, 100, 300, 100, 80, 100, 80, 100],
};

export interface OpcoesVibracao {
  servico: Servico;
  ligada: boolean;
  ritmoAtivo?: boolean;
}

export const temVibracao = typeof navigator !== "undefined" && typeof navigator.vibrate === "function";

export function podeVibrar(servico: Servico): boolean {
  return servico === "samu" || servico === "bombeiros";
}

export function vibrar(evento: EventoVibracao, { servico, ligada, ritmoAtivo = false }: OpcoesVibracao): boolean {
  if (!podeVibrar(servico) || !ligada || ritmoAtivo || !temVibracao) return false;
  const padrao = PADROES[evento];
  if (!padrao) return false;
  try {
    return navigator.vibrate(padrao);
  } catch {
    return false;
  }
}
