import type { Servico } from "./contrato";

export interface InfoServico {
  nome: string;
  artigo: string;
  numero: string;
  cor: string;
  tint: string;
}

export const SERVICOS: Record<Servico, InfoServico> = {
  policia: { nome: "Polícia", artigo: "a", numero: "190", cor: "var(--blue)", tint: "var(--blue-tint)" },
  bombeiros: { nome: "Bombeiros", artigo: "os", numero: "193", cor: "var(--orange)", tint: "var(--orange-tint)" },
  samu: { nome: "SAMU", artigo: "o", numero: "192", cor: "var(--red)", tint: "var(--red-tint)" },
};

export const ORDEM_SERVICOS: Servico[] = ["policia", "bombeiros", "samu"];

export const ENDERECO_DEMO = {
  endereco: "Av. Epitácio Pessoa, 1000, Tambaú, João Pessoa - PB",
  lat: -7.115,
  lon: -34.835,
};
