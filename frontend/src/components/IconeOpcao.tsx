import {
  Bandage,
  Check,
  Cloud,
  Crosshair,
  DoorClosed,
  Droplet,
  EyeOff,
  Flame,
  Hand,
  HelpCircle,
  User,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";

interface Visual {
  Icone: LucideIcon;
  cor: string;
  tint: string;
  pictograma?: string;
}

const picto = (nome: string) => `/pictogramas/${nome}.png`;

const VERDE = { cor: "var(--green)", tint: "var(--green-tint)" };
const VERMELHO = { cor: "var(--red)", tint: "var(--red-tint)" };
const CINZA = { cor: "var(--text-2)", tint: "var(--grey-tint)" };
const AZUL = { cor: "var(--blue)", tint: "var(--blue-tint)" };
const LARANJA = { cor: "var(--orange)", tint: "var(--orange-tint)" };

const MAPA: Record<string, Visual> = {
  sim: { Icone: Check, ...VERDE, pictograma: picto("sim") },
  nao: { Icone: X, ...VERMELHO, pictograma: picto("nao") },
  nao_sei: { Icone: HelpCircle, ...CINZA, pictograma: picto("nao_sei") },
  arma: { Icone: Crosshair, ...VERMELHO, pictograma: picto("arma") },
  sem_arma: { Icone: Hand, ...VERDE, pictograma: picto("sem_arma") },
  pessoa: { Icone: User, ...AZUL },
  ferido: { Icone: Bandage, ...VERMELHO, pictograma: picto("ferido") },
  fogo: { Icone: Flame, ...LARANJA, pictograma: picto("fogo") },
  fumaca: { Icone: Cloud, ...CINZA, pictograma: picto("fumaca") },
  eu: { Icone: User, ...AZUL, pictograma: picto("eu") },
  outra_pessoa: { Icone: Users, ...AZUL, pictograma: picto("outra_pessoa") },
  sangue: { Icone: Droplet, ...VERMELHO, pictograma: picto("sangue") },
  escondido: { Icone: EyeOff, ...AZUL, pictograma: picto("esconder") },
  preso: { Icone: DoorClosed, ...LARANJA },
};

export function iconeConhecido(chave: string) {
  return chave in MAPA;
}

export function ehEmoji(chave: string) {
  return /\p{Extended_Pictographic}/u.test(chave);
}

export function visualOpcao(chave: string): Visual {
  return MAPA[chave] ?? { Icone: HelpCircle, ...CINZA };
}

const RESPOSTAS_BASICAS = new Set(["sim", "nao", "nao_sei"]);

export function pictogramaDaOpcao(o: { id: string; icone: string }) {
  if (RESPOSTAS_BASICAS.has(o.id)) return MAPA[o.id].pictograma;
  return MAPA[o.icone]?.pictograma ?? MAPA[o.id]?.pictograma;
}

const ASSUNTO: Record<string, string> = {
  samu_respirando: picto("respirar"),
  samu_sangue: picto("sangue"),
  pol_agressor: picto("agressor"),
  pol_ferido: picto("ferido"),
  pol_escondido: picto("esconder"),
  bomb_ferido: picto("ferido"),
};

export function pictogramaDoAssunto(perguntaId: string) {
  return ASSUNTO[perguntaId];
}
