import type { EstadoLigacao, Servico } from "./contrato";
import { podeVibrar, vibrar, type EventoVibracao } from "./vibrar.js";

const CASO: Record<Servico, string> = { policia: "policia", bombeiros: "bombeiro", samu: "samu" };

const POR_ESTADO: Partial<Record<EstadoLigacao, EventoVibracao>> = {
  central_atendeu: "atendeu",
  dados_repassados: "dados_repassados",
  socorro_confirmado: "socorro_confirmado",
  sem_confirmacao: "sem_confirmacao",
  ligacao_caiu: "sem_confirmacao",
};

export function vibracaoDisponivel(servico: Servico) {
  return podeVibrar(CASO[servico]) && typeof navigator !== "undefined" && typeof navigator.vibrate === "function";
}

export function vibrarEvento(evento: EventoVibracao, servico: Servico, ligado: boolean) {
  vibrar(evento, { caso: CASO[servico], ligado, ritmoAtivo: false });
}

export function vibrarEstado(estado: EstadoLigacao, servico: Servico, ligado: boolean) {
  const evento = POR_ESTADO[estado];
  if (evento) vibrarEvento(evento, servico, ligado);
}
