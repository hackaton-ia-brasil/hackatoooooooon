export type EventoVibracao =
  | "toque"
  | "nova_pergunta"
  | "ligando"
  | "atendeu"
  | "dados_repassados"
  | "socorro_confirmado"
  | "sem_confirmacao";

export const PADROES: Record<EventoVibracao, number[]>;

export function podeVibrar(caso: string): boolean;

export function vibrar(
  evento: EventoVibracao,
  opcoes?: { caso?: string; ligado?: boolean; ritmoAtivo?: boolean },
): boolean;
