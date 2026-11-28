import { Vibrate, VibrateOff } from "lucide-react";
import type { Servico } from "../contrato";
import { vibracaoDisponivel } from "../vibracao";

interface Props {
  servico: Servico;
  ligada: boolean;
  aoMudar: (ligada: boolean) => void;
}

export function BotaoVibracao({ servico, ligada, aoMudar }: Props) {
  if (!vibracaoDisponivel(servico)) return null;
  return (
    <button className={`btn-vibracao${ligada ? " ligada" : ""}`} aria-pressed={ligada} onClick={() => aoMudar(!ligada)}>
      {ligada ? <Vibrate size={20} /> : <VibrateOff size={20} />}
      {ligada ? "Vibração ligada" : "Vibração desligada"}
    </button>
  );
}
