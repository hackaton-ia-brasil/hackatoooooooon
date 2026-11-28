import { Vibrate, VibrateOff } from "lucide-react";
import type { Servico } from "../contrato";
import { vibracaoDisponivel } from "../vibracao";

interface Props {
  servico: Servico;
  ligada: boolean;
  aoMudar: (ligada: boolean) => void;
  compacto?: boolean;
}

export function BotaoVibracao({ servico, ligada, aoMudar, compacto = false }: Props) {
  if (!vibracaoDisponivel(servico)) return null;
  if (compacto) {
    return (
      <button
        className={`btn-vibracao-redondo${ligada ? " ligada" : ""}`}
        aria-pressed={ligada}
        aria-label={ligada ? "Vibração ligada" : "Vibração desligada"}
        title={ligada ? "Vibração ligada" : "Vibração desligada"}
        onClick={() => aoMudar(!ligada)}
      >
        {ligada ? <Vibrate size={22} /> : <VibrateOff size={22} />}
      </button>
    );
  }
  return (
    <button className={`btn-vibracao${ligada ? " ligada" : ""}`} aria-pressed={ligada} onClick={() => aoMudar(!ligada)}>
      {ligada ? <Vibrate size={20} /> : <VibrateOff size={20} />}
      {ligada ? "Vibração ligada" : "Vibração desligada"}
    </button>
  );
}
