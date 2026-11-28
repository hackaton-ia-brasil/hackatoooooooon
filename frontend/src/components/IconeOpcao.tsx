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
}

const VERDE = { cor: "var(--green)", tint: "var(--green-tint)" };
const VERMELHO = { cor: "var(--red)", tint: "var(--red-tint)" };
const CINZA = { cor: "var(--text-2)", tint: "var(--grey-tint)" };
const AZUL = { cor: "var(--blue)", tint: "var(--blue-tint)" };
const LARANJA = { cor: "var(--orange)", tint: "var(--orange-tint)" };

const MAPA: Record<string, Visual> = {
  sim: { Icone: Check, ...VERDE },
  nao: { Icone: X, ...VERMELHO },
  nao_sei: { Icone: HelpCircle, ...CINZA },
  arma: { Icone: Crosshair, ...VERMELHO },
  sem_arma: { Icone: Hand, ...VERDE },
  pessoa: { Icone: User, ...AZUL },
  ferido: { Icone: Bandage, ...VERMELHO },
  fogo: { Icone: Flame, ...LARANJA },
  fumaca: { Icone: Cloud, ...CINZA },
  eu: { Icone: User, ...AZUL },
  outra_pessoa: { Icone: Users, ...AZUL },
  sangue: { Icone: Droplet, ...VERMELHO },
  escondido: { Icone: EyeOff, ...AZUL },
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
