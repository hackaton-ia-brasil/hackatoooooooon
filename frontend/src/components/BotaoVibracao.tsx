import { Vibrate, VibrateOff } from "lucide-react";
import type { Servico } from "../contrato";
import { podeVibrar, temVibracao, vibrar } from "../vibracao";

// Liga/desliga a vibração. Não aparece na polícia nem em celular sem vibração (iPhone).
export function BotaoVibracao({ servico, ligada, aoMudar }: { servico: Servico; ligada: boolean; aoMudar: (v: boolean) => void }) {
  if (!podeVibrar(servico) || !temVibracao) return null;
  const mudar = () => {
    aoMudar(!ligada);
    if (!ligada) vibrar("toque", { servico, ligada: true }); // a pessoa sente que ligou
  };
  return (
    <button className={`botao-vibracao${ligada ? " ligada" : ""}`} aria-pressed={ligada} onClick={mudar}>
      {ligada ? <Vibrate size={22} /> : <VibrateOff size={22} />}
      {ligada ? "Vibração ligada" : "Vibração desligada"}
    </button>
  );
}
